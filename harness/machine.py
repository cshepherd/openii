"""Run OpenII firmware in the fast tier: CPU + IIe bus + traps + hooks.

The two ways in:
  Machine.boot()  -- power on through the reset vector and run.
  Machine.call()  -- JSR an entry from a RAM trampoline and stop when it
                     returns to the sentinel after the JSR (spec section 8).

Outcomes are explicit: RETURNED, TRAP_UNSUPPORTED (a BRK in ROM: an
unimplemented entry or the fill), TRAP_UNDEFINED_OPCODE, HOOK_STOP,
STOPPED_AT (a requested PC), or TIMEOUT.  Nothing is inferred from silence.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .cpu65c02 import CPU, UndefinedOpcode
from .iie import IIe

REPO = Path(__file__).resolve().parent.parent
DEFAULT_ROM = REPO / "dist" / "openii-iie-enhanced.rom"
DEFAULT_SYMS = REPO / "dist" / "openii.sym.json"

RETURNED = "RETURNED"
TRAP_UNSUPPORTED = "TRAP_UNSUPPORTED"
TRAP_UNDEFINED = "TRAP_UNDEFINED_OPCODE"
HOOK_STOP = "HOOK_STOP"
STOPPED_AT = "STOPPED_AT"
TIMEOUT = "TIMEOUT"
WAITING_FOR_KEY = "WAITING_FOR_KEY"


@dataclass
class HookCall:
    address: int
    a: int
    x: int
    y: int
    p: int
    sp: int
    cycle: int


@dataclass
class Result:
    outcome: str
    pc: int
    a: int
    x: int
    y: int
    p: int
    sp: int
    cycles: int
    detail: str = ""
    hook_calls: dict[int, list[HookCall]] = field(default_factory=dict)

    @property
    def regs(self) -> dict:
        return {"a": self.a, "x": self.x, "y": self.y, "p": self.p, "sp": self.sp}


class Machine:
    def __init__(self, rom: bytes | None = None, symbols: dict | None = None,
                 seed: int = 0x0A11E, ram_fill: int | bytes | None = None):
        if rom is None:
            rom = DEFAULT_ROM.read_bytes()
        if symbols is None and DEFAULT_SYMS.exists():
            symbols = json.loads(DEFAULT_SYMS.read_text())
        self.syms: dict[str, int] = {k: int(v, 16) for k, v in (symbols or {}).get("symbols", {}).items()}
        self.unused: list[tuple[int, int]] = [(int(a, 16), n) for a, n in (symbols or {}).get("unused", [])]
        self.names: dict[int, str] = {}
        for k, v in sorted(self.syms.items()):
            self.names.setdefault(v, k)
        self.bus = IIe(rom, seed=seed, ram_fill=ram_fill)
        self.cpu = CPU(self.bus)
        self.bus.cycle_source = lambda: self.cpu.cycles
        self.hooks: dict[int, Callable[["Machine", HookCall], str | None]] = {}

    # ----------------------------------------------------------- utilities
    def addr(self, name_or_addr) -> int:
        if isinstance(name_or_addr, int):
            return name_or_addr
        if name_or_addr in self.syms:
            return self.syms[name_or_addr]
        return int(name_or_addr.lstrip("$"), 16)

    def describe(self, addr: int) -> str:
        best = None
        for a, n in self.names.items():
            if a <= addr and (best is None or a > best[0]):
                best = (a, n)
        if best and addr - best[0] < 0x100:
            off = addr - best[0]
            return f"${addr:04X} ({best[1]}{'+%d' % off if off else ''})"
        return f"${addr:04X}"

    def poke(self, addr: int, data: bytes | list[int] | int) -> None:
        if isinstance(data, int):
            data = [data]
        for i, b in enumerate(data):
            self.bus.main[addr + i] = b & 0xFF

    def peek(self, addr: int, n: int = 1) -> bytes:
        return bytes(self.bus.main[addr:addr + n])

    def screen(self, hide_cursor: bool = False) -> list[str]:
        """The 40-column text rows.  hide_cursor: KEYIN's cursor ($FF in the
        cell at CV, CH while it waits) reads as a space."""
        lines = self.bus.text_lines()
        if hide_cursor:
            cv, ch = self.bus.main[0x25], self.bus.main[0x24]
            if cv < len(lines) and ch < len(lines[cv]) and lines[cv][ch] == "\x7f":
                lines[cv] = lines[cv][:ch] + " " + lines[cv][ch + 1:]
        return lines

    def hook(self, addr: int, fn: Callable[["Machine", HookCall], str | None]) -> None:
        """fn returns "rts" to return from the hooked routine, "stop" to end the
        run, or "jump" after setting cpu.pc itself."""
        self.hooks[addr] = fn

    def install_boot_card(self, slot: int, sector0: bytes) -> None:
        """A stand-in for a 16-sector disk controller's boot ROM, following the
        documented boot convention: the card finds its own slot (JSR to the
        IORTS entry, then the return address's high byte off the stack: real
        65C02 code, so IORTS is exercised as cards use it), puts track 0
        sector 0 at $0800 and jumps to $0801 with X = slot * 16.  No Apple
        code: the simulator never holds card ROM bytes (CLAUDE.md)."""
        if len(sector0) != 256:
            raise ValueError("sector 0 must be 256 bytes")
        iorts = self.syms["IORTS"]
        hi = 0xC0 | slot
        rom = bytearray(256)                     # fill BRK: a stray jump traps
        rom[0x00:0x06] = bytes([0xA2, 0x20, 0xA0, 0x00, 0xA2, 0x03])  # signature in operands
        rom[0x06:0x09] = bytes([0x20, iorts & 0xFF, iorts >> 8])        # JSR IORTS
        rom[0x09:0x12] = bytes([0xBA, 0xBD, 0x00, 0x01, 0x0A, 0x0A, 0x0A, 0x0A, 0xAA])
        # TSX; LDA $0100,X; ASL x4; TAX -> X = slot * 16; then the "read" at $Cn12
        self.bus.slot_rom[slot] = bytes(rom)

        def read_sector(m: "Machine", call: HookCall) -> str:
            if call.x != slot << 4:
                raise AssertionError(f"stand-in card found slot ${call.x:02X}, it is in slot {slot}")
            m.poke(0x0800, sector0)
            m.cpu.pc = 0x0801
            return "jump"
        self.hook((hi << 8) | 0x12, read_sector)

    def _rts(self) -> None:
        lo = self.cpu.pull()
        hi = self.cpu.pull()
        self.cpu.pc = ((hi << 8) | lo) + 1 & 0xFFFF

    # ---------------------------------------------------------------- runs
    def run(self, max_cycles: int, stop_at: set[int] | None = None,
            sentinel: int | None = None, stop_when_waiting: bool = False,
            trap_rom_brk: bool = True) -> Result:
        """trap_rom_brk=False lets the firmware's own BRK handler run, to test
        what a user sees; the default stops on the BRK and names the entry."""
        cpu, bus = self.cpu, self.bus
        stop_at = stop_at or set()
        hooks = self.hooks
        calls: dict[int, list[HookCall]] = {}
        limit = cpu.cycles + max_cycles
        kbd_polls = 0
        outcome, detail = TIMEOUT, ""
        while cpu.cycles < limit:
            pc = cpu.pc
            if pc == sentinel:
                outcome = RETURNED
                break
            if pc in stop_at:
                outcome = STOPPED_AT
                break
            h = hooks.get(pc)
            if h is not None:
                hc = HookCall(pc, cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp, cpu.cycles)
                calls.setdefault(pc, []).append(hc)
                act = h(self, hc)
                if act == "stop":
                    outcome = HOOK_STOP
                    break
                if act == "rts":
                    self._rts()
                    cpu.cycles += 6
                    continue
                if act == "jump":
                    continue
            if trap_rom_brk and pc >= 0xC100 and bus.rom_mapped(pc) and bus.peek(pc) == 0x00:
                outcome = TRAP_UNSUPPORTED
                detail = f"BRK in ROM at {self.describe(pc)}"
                break
            if stop_when_waiting and not bus.kbd_strobe and not bus.keys:
                n = len(bus.events)
                try:
                    cpu.step()
                except UndefinedOpcode as e:
                    outcome, detail = TRAP_UNDEFINED, str(e)
                    break
                if len(bus.events) > n and bus.events[-1].addr == 0xC000:
                    kbd_polls += 1
                    if kbd_polls > 64:
                        outcome = WAITING_FOR_KEY
                        break
                continue
            try:
                cpu.step()
            except UndefinedOpcode as e:
                outcome, detail = TRAP_UNDEFINED, str(e)
                break
        return Result(outcome, cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p | 0x20, cpu.sp,
                      cpu.cycles, detail, calls)

    def boot(self, max_cycles: int = 2_000_000, **kw) -> Result:
        self.bus.reset()
        self.cpu.reset()
        return self.run(max_cycles, **kw)

    def call(self, entry, a: int = 0, x: int = 0, y: int = 0, p: int = 0x24,
             sp: int = 0xFF, trampoline: int = 0x0800, max_cycles: int = 1_000_000,
             **kw) -> Result:
        """JSR entry from RAM at `trampoline`; RETURNED when it comes back."""
        target = self.addr(entry)
        self.poke(trampoline, [0x20, target & 0xFF, target >> 8, 0x80, 0xFE])  # JSR; BRA *
        cpu = self.cpu
        cpu.a, cpu.x, cpu.y, cpu.sp = a, x, y, sp
        cpu.set_p(p)
        cpu.pc = trampoline
        start = cpu.cycles
        r = self.run(max_cycles, sentinel=trampoline + 3, **kw)
        r.cycles = cpu.cycles - start
        return r


def fill_trap_addr(rom: bytes, unused: list[tuple[int, int]]) -> int:
    """An address the 16 KiB $C000-$FFFF image does not use: it traps as a
    stub entry does.  `unused` is the build's own record (openii.sym.json:
    address and length of each run of fill): the image is too full for a
    search for zeros to tell fill from an operand.  The start of the longest
    run in $D000-$FFEF of two bytes or more, so that the BRK and the byte
    after it are both fill; the record is checked against the image."""
    runs = [(n, a) for a, n in unused if n >= 2 and 0xD000 <= a and a + n <= 0xFFF0]
    if not runs:
        raise ValueError("no run of two unused bytes in $D000-$FFEF")
    n, a = max(runs, key=lambda r: (r[0], -r[1]))
    if rom[a - 0xC000:a - 0xC000 + n] != bytes(n):
        raise ValueError(f"${a:04X}: the build's record of unused bytes does not match the image")
    return a
