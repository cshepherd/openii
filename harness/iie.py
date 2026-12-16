"""An enhanced Apple IIe bus for OpenII's fast test tier.

What it models: 64 KiB main + 64 KiB aux RAM; language-card RAM (two 4 KiB
$D000 banks and $E000-$FFFF, per main/aux); the 16 KiB motherboard ROM at
$C000-$FFFF; the auxiliary-memory switches (80STORE, RAMRD, RAMWRT, ALTZP),
INTCXROM, SLOTC3ROM and the internal $C800 latch; display switches; the
keyboard latch and strobe; buttons; the speaker and cassette output (as
events); a played cassette input signal; and the language-card switch sequence.

Everything here is a HYPOTHESIS about the hardware, written from public
documentation (spec section 4).  The MAME tier is the arbiter, and tests in
tests/unit/test_iie.py name which behaviours still need a MAME cross-check.

THE FLOATING BUS IS NOT ZERO.  Status reads ($C011-$C01F) define bit 7; their
low seven bits are the keyboard latch's (basic.hires.switches.001 notes: $C015
read $0D after Return on the reference).  Empty slot space returns whatever
the video scanner left on the bus: those bits come from a seeded generator,
so firmware that leans on them misbehaves here deterministically instead of
passing by luck.
"""

from __future__ import annotations

import bisect
import random
from dataclasses import dataclass, field

ROM_BASE = 0xC000


@dataclass
class Event:
    cycle: int
    kind: str          # "r" / "w"
    addr: int
    value: int


@dataclass
class Switches:
    store80: bool = False
    ramrd: bool = False
    ramwrt: bool = False
    intcxrom: bool = False
    altzp: bool = False
    slotc3rom: bool = False      # False = internal C3 ROM ($C00A)
    col80: bool = False
    altchar: bool = False
    text: bool = True
    mixed: bool = False
    page2: bool = False
    hires: bool = False
    an: list = field(default_factory=lambda: [False] * 4)
    intc8rom: bool = False
    # language card
    lc_bank2: bool = True
    lc_read_ram: bool = False
    lc_write: bool = False
    lc_prewrite: bool = False


# MAME's apple2ee main RAM at power-up: $00 at even addresses, $FF at odd,
# in zero page and $2000-$3FFF, the same in every run (basic.hcolor.e4.001
# answer 4).  Auxiliary and bank-1 RAM were not measured; they get the same.
REFERENCE_RAM = bytes([0x00, 0xFF])


class IIe:
    def __init__(self, rom: bytes, seed: int = 0x0A11E, ram_fill: int | bytes | None = None):
        """ram_fill: None for random power-up RAM (the default: it finds code
        that reads what it never set), a byte, or a pattern repeated from
        address 0 (REFERENCE_RAM: what the reference runs start with)."""
        if len(rom) != 0x4000:
            raise ValueError(f"motherboard ROM must be 16384 bytes, got {len(rom)}")
        self.rom = bytes(rom)
        rng = random.Random(seed)
        if isinstance(ram_fill, int):
            ram_fill = bytes([ram_fill])

        def fresh(n: int) -> bytearray:
            if ram_fill is None:
                return bytearray(rng.randbytes(n))
            return bytearray((ram_fill * (n // len(ram_fill) + 1))[:n])
        self.main = fresh(0x10000)
        self.aux = fresh(0x10000)
        # Language card bank-1 $D000 RAM, one per 64K bank; bank 2 and
        # $E000-$FFFF live in main/aux at their own addresses.
        self.lc1_main = fresh(0x1000)
        self.lc1_aux = fresh(0x1000)
        self.sw = Switches()
        self._float = random.Random(seed ^ 0x5A5A)
        self.cycle_source = lambda: 0
        # Paddles: each input stays high for paddle_cycles[n] cycles after a
        # $C07x access (TRM87 p.42: about 3 ms full scale).  An open input
        # (None) never falls.  Open by default, as on a machine with nothing
        # plugged in and in MAME's default run (monitor.pread.entry.001: Y $FF).
        self.paddle_cycles: list[int | None] = [None, None, None, None]
        self._ptrig = -10**9
        # Cassette input ($C060 bit 7, TRM87 p.42): a played signal is a list
        # of edge times (cycles); the level flips at each.  With nothing
        # played it reads 0.  NEEDS_MAME: the idle level and the polarity.
        self.cassette_edges: list[int] = []
        self.cassette_level0 = False
        self.events: list[Event] = []
        self.trace_io = True
        self.keys: list[int] = []
        self.kbd_latch = 0x00
        self.kbd_strobe = False
        self.buttons = [False, False, False]
        self.slot_rom: dict[int, bytes] = {}       # slot -> 256 bytes ($Cn00)
        self.slot_io: dict[int, object] = {}       # slot -> card, read(reg) / write(reg, v), reg 0-15
        self.writes: dict[int, int] | None = None   # (bank<<16 | addr) -> value, when recording

    # ------------------------------------------------------------------ reset
    def reset(self) -> None:
        """The RESET line.  The MMU's memory switches return to their power-on
        state, so the CPU fetches the vector from ROM whatever software left
        mapped.  Display switches (IOU) are left alone: firmware sets those.
        NEEDS_MAME: the exact set, and the language card's write state."""
        sw = self.sw
        sw.store80 = sw.ramrd = sw.ramwrt = sw.intcxrom = sw.altzp = False
        sw.slotc3rom = sw.intc8rom = False
        sw.lc_bank2, sw.lc_read_ram, sw.lc_write, sw.lc_prewrite = True, False, False, False

    # ------------------------------------------------------------------ util
    def floating(self) -> int:
        return self._float.getrandbits(8)

    def _status(self, flag: bool) -> int:
        return (0x80 if flag else 0) | (self.floating() & 0x7F)

    def play_cassette(self, gaps: list[int], level: bool = False) -> None:
        """Start a cassette signal now: input at `level`, flipping after each
        gap (cycles) in turn, then staying where the last flip left it."""
        t, edges = self.cycle_source(), []
        for g in gaps:
            t += g
            edges.append(t)
        self.cassette_edges, self.cassette_level0 = edges, level

    def cassette_in(self) -> bool:
        n = bisect.bisect_right(self.cassette_edges, self.cycle_source())
        return self.cassette_level0 ^ bool(n & 1)

    def cassette_out_gaps(self, since: int = 0) -> list[int]:
        """Cycles between consecutive cassette-output ($C020-$C02F) accesses
        at or after cycle `since`: each access flips the output, so these
        are the gaps a recording would replay."""
        ts = [e.cycle for e in self.events if 0xC020 <= e.addr <= 0xC02F and e.cycle >= since]
        return [b - a for a, b in zip(ts, ts[1:])]

    def type_keys(self, text: str | bytes) -> None:
        data = text.encode() if isinstance(text, str) else text
        for b in data:
            self.keys.append((0x0D if b == 0x0A else b) | 0x80)
        self._latch_next()

    def _latch_next(self) -> None:
        if not self.kbd_strobe and self.keys:
            self.kbd_latch = self.keys.pop(0)
            self.kbd_strobe = True

    # ------------------------------------------------------ bank resolution
    def _ram_bank(self, addr: int, write: bool) -> bytearray:
        """Main or aux array for a RAM address $0000-$BFFF."""
        sw = self.sw
        if addr < 0x0200:
            return self.aux if sw.altzp else self.main
        if sw.store80:
            if 0x0400 <= addr < 0x0800 or (sw.hires and 0x2000 <= addr < 0x4000):
                return self.aux if sw.page2 else self.main
        aux = sw.ramwrt if write else sw.ramrd
        return self.aux if aux else self.main

    def _lc_ram(self, addr: int) -> tuple[bytearray, int]:
        aux = self.sw.altzp
        if addr < 0xE000 and not self.sw.lc_bank2:
            return (self.lc1_aux if aux else self.lc1_main), addr - 0xD000
        return (self.aux if aux else self.main), addr

    # ------------------------------------------------------------- bus API
    def read(self, addr: int) -> int:
        if addr < 0xC000:
            return self._ram_bank(addr, False)[addr]
        if addr < 0xC100:
            v = self._io(addr, None)
            return v
        if addr < 0xD000:
            return self._cx_read(addr)
        if self.sw.lc_read_ram:
            mem, off = self._lc_ram(addr)
            return mem[off]
        return self.rom[addr - ROM_BASE]

    def write(self, addr: int, v: int) -> None:
        if addr < 0xC000:
            bank = self._ram_bank(addr, True)
            bank[addr] = v
            if self.writes is not None:
                self.writes[((1 if bank is self.aux else 0) << 16) | addr] = v
            return
        if addr < 0xC100:
            self._io(addr, v)
            return
        if addr < 0xD000:
            self._cx_touch(addr)
            return
        if self.sw.lc_write:
            mem, off = self._lc_ram(addr)
            mem[off] = v
            if self.writes is not None:
                tag = 2 if mem in (self.lc1_main, self.lc1_aux) else 1 if mem is self.aux else 0
                self.writes[(tag << 16) | addr] = v

    def peek(self, addr: int) -> int:
        """A read with no side effects, for the harness (never for the CPU)."""
        if addr < 0xC000:
            return self._ram_bank(addr, False)[addr]
        if addr < 0xC100:
            return 0
        if addr < 0xD000:
            if self._cx_internal(addr):
                return self.rom[addr - ROM_BASE]
            return 0
        if self.sw.lc_read_ram:
            mem, off = self._lc_ram(addr)
            return mem[off]
        return self.rom[addr - ROM_BASE]

    def rom_mapped(self, addr: int) -> bool:
        """True when a CPU fetch at addr would come from the motherboard ROM."""
        if addr < 0xC100:
            return False
        if addr < 0xD000:
            return self._cx_internal(addr)
        return not self.sw.lc_read_ram

    # --------------------------------------------------------- $C100-$CFFF
    def _cx_internal(self, addr: int) -> bool:
        sw = self.sw
        if sw.intcxrom:
            return True
        if 0xC300 <= addr < 0xC400:
            return not sw.slotc3rom
        if addr >= 0xC800:
            return sw.intc8rom
        return False

    def _cx_touch(self, addr: int) -> None:
        if 0xC300 <= addr < 0xC400 and not self.sw.slotc3rom:
            self.sw.intc8rom = True
        if addr == 0xCFFF:
            self.sw.intc8rom = False

    def _cx_read(self, addr: int) -> int:
        internal = self._cx_internal(addr)
        self._cx_touch(addr)
        if internal:
            return self.rom[addr - ROM_BASE]
        if addr < 0xC800:
            slot = (addr >> 8) & 7
            rom = self.slot_rom.get(slot)
            if rom is not None:
                return rom[addr & 0xFF]
        return self.floating()

    # ----------------------------------------------------------- $C000-$C0FF
    def _io(self, addr: int, value: int | None) -> int:
        write = value is not None
        if self.trace_io:
            self.events.append(Event(self.cycle_source(), "w" if write else "r", addr, value if write else -1))
        sw = self.sw
        lo = addr & 0xFF
        if lo < 0x10:
            if write:
                flag = bool(lo & 1)
                name = ("store80", "ramrd", "ramwrt", "intcxrom", "altzp",
                        "slotc3rom", "col80", "altchar")[lo >> 1]
                # $C00A = internal C3 ROM, $C00B = slot C3 ROM: "slotc3rom"
                # is set by the odd address like the rest.
                setattr(sw, name, flag)
                return 0
            return self.kbd_latch if self.kbd_strobe else self.kbd_latch & 0x7F
        if lo == 0x10:
            any_down = self.kbd_strobe
            v = (0x80 if any_down else 0) | (self.kbd_latch & 0x7F)
            self.kbd_strobe = False
            self._latch_next()
            return v
        if lo < 0x20:
            if write:
                return 0
            flags = {
                0x11: sw.lc_bank2, 0x12: sw.lc_read_ram, 0x13: sw.ramrd,
                0x14: sw.ramwrt, 0x15: sw.intcxrom, 0x16: sw.altzp,
                0x17: sw.slotc3rom, 0x18: sw.store80,
                0x19: False,  # VBL: polarity unverified; see test_iie
                0x1A: sw.text, 0x1B: sw.mixed, 0x1C: sw.page2,
                0x1D: sw.hires, 0x1E: sw.altchar, 0x1F: sw.col80,
            }
            return (0x80 if flags[lo] else 0) | (self.kbd_latch & 0x7F)
        if 0x30 <= lo < 0x40 or 0x20 <= lo < 0x30:
            return self.floating()        # speaker / cassette: recorded as events
        if 0x50 <= lo < 0x58:
            flag = bool(lo & 1)
            attr = ("text", "mixed", "page2", "hires")[(lo - 0x50) >> 1]
            if attr == "text":
                sw.text = flag
            else:
                setattr(sw, attr, flag)
            return self.floating()
        if 0x58 <= lo < 0x60:
            sw.an[(lo - 0x58) >> 1] = bool(lo & 1)
            return self.floating()
        if 0x60 <= lo < 0x70:
            n = lo & 7
            if n in (1, 2, 3):
                return self._status(self.buttons[n - 1])
            if 4 <= n <= 7:
                pc = self.paddle_cycles[n - 4]
                return self._status(pc is None or self.cycle_source() - self._ptrig < pc)
            return self._status(self.cassette_in())
        if 0x70 <= lo < 0x80:
            self._ptrig = self.cycle_source()
            return self.floating()
        if 0x80 <= lo < 0x90:
            self._lc_switch(lo, write)
            return self.floating()
        card = self.slot_io.get((lo >> 4) - 8)
        if card is not None:
            if write:
                card.write(lo & 0x0F, value)
            else:
                v = card.read(lo & 0x0F)
                if v is not None:
                    return v
        return self.floating()            # slot I/O, nothing installed

    def _lc_switch(self, lo: int, write: bool) -> None:
        sw = self.sw
        sw.lc_bank2 = not (lo & 0x08)
        sw.lc_read_ram = (lo & 3) in (0, 3)
        if lo & 1:
            if write:
                sw.lc_prewrite = False
            else:
                if sw.lc_prewrite:
                    sw.lc_write = True
                sw.lc_prewrite = True
        else:
            sw.lc_prewrite = False
            sw.lc_write = False

    # ------------------------------------------------------------- screen
    def text_row_base(self, row: int, page: int = 1) -> int:
        return (0x0400 if page == 1 else 0x0800) + (row & 7) * 0x80 + (row >> 3) * 0x28

    def text_cells(self, page: int = 1, cols80: bool | None = None) -> list[list[int]]:
        """Raw screen codes, 24 rows, read from RAM without side effects."""
        if cols80 is None:
            cols80 = self.sw.col80
        rows = []
        for r in range(24):
            base = self.text_row_base(r, page)
            if cols80:
                row = []
                for c in range(40):
                    row.append(self.aux[base + c])
                    row.append(self.main[base + c])
            else:
                row = list(self.main[base:base + 40])
            rows.append(row)
        return rows

    def text_lines(self, page: int = 1, cols80: bool | None = None) -> list[str]:
        return ["".join(decode_char(c, self.sw.altchar) for c in row)
                for row in self.text_cells(page, cols80)]


def decode_char(code: int, altchar: bool = False) -> str:
    """Screen code -> printable ASCII, attribute discarded."""
    if code >= 0x80:
        c = code & 0x7F
        if c < 0x20:
            c += 0x40
        return chr(c)
    if altchar and 0x40 <= code < 0x60:
        return "~"                        # MouseText: no ASCII equivalent
    c = code & 0x3F
    if altchar and code >= 0x60:
        return chr(code)                  # inverse lowercase
    return chr(c + 0x40 if c < 0x20 else c)
