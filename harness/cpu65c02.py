"""A 65C02 core for OpenII's fast test tier.

Scope: the CMOS 65C02 instruction set as fitted to the enhanced Apple IIe --
the NMOS set plus BRA, PHX/PHY/PLX/PLY, STZ, TRB/TSB, (zp) addressing,
JMP (abs,X), BIT #imm/zp,X/abs,X, INC A/DEC A.  The Rockwell/WDC bit
instructions (RMB/SMB/BBR/BBS) and WAI/STP are NOT part of that CPU, and the
CPU's undefined opcodes are not something OpenII's firmware may execute, so by
default executing any of them raises UndefinedOpcode instead of quietly
running a NOP.  `strict=False` gives the documented NOP widths instead.

What it does not model: dummy bus cycles.  A soft switch hit only by an
instruction's dummy read will not fire here.  OpenII firmware must not depend
on that, and the MAME tier is the arbiter for anything that does.

The bus is any object with read(addr) -> int and write(addr, value).
"""

from __future__ import annotations

FLAG_C = 0x01
FLAG_Z = 0x02
FLAG_I = 0x04
FLAG_D = 0x08
FLAG_B = 0x10
FLAG_U = 0x20
FLAG_V = 0x40
FLAG_N = 0x80


class UndefinedOpcode(Exception):
    def __init__(self, pc: int, opcode: int):
        super().__init__(f"undefined 65C02 opcode ${opcode:02X} at ${pc:04X}")
        self.pc = pc
        self.opcode = opcode


# Undefined opcodes of the 65C02: (size, cycles) when run as NOPs.
_UNDEF_NOPS: dict[int, tuple[int, int]] = {}
for _op in (0x02, 0x22, 0x42, 0x62, 0x82, 0xC2, 0xE2):
    _UNDEF_NOPS[_op] = (2, 2)
_UNDEF_NOPS[0x44] = (2, 3)
for _op in (0x54, 0xD4, 0xF4):
    _UNDEF_NOPS[_op] = (2, 4)
_UNDEF_NOPS[0x5C] = (3, 8)
_UNDEF_NOPS[0xDC] = (3, 4)
_UNDEF_NOPS[0xFC] = (3, 4)
for _hi in range(16):
    for _lo in (0x3, 0xB, 0x7, 0xF):
        _UNDEF_NOPS[(_hi << 4) | _lo] = (1, 1)
# $CB (WAI) and $DB (STP) are in the $xB column above: undefined on this CPU.


class CPU:
    """variant="65c02": the enhanced IIe's CPU.  variant="wdc65c02" adds the
    Rockwell/WDC bit instructions, ONLY so the published 65C02 extended-opcode
    test (which exercises them) can validate everything else this core does."""

    def __init__(self, bus, strict: bool = True, variant: str = "65c02"):
        if variant not in ("65c02", "wdc65c02"):
            raise ValueError(f"unknown 65C02 variant {variant!r}")
        self.bus = bus
        self.strict = strict
        self.variant = variant
        self.a = 0
        self.x = 0
        self.y = 0
        self.sp = 0xFF
        self.pc = 0
        self.p = FLAG_U | FLAG_I
        self.cycles = 0
        self._ops = _build_table(self)

    # -- registers ---------------------------------------------------------
    def get_p(self) -> int:
        return self.p | FLAG_U | FLAG_B

    def set_p(self, v: int) -> None:
        self.p = (v | FLAG_U) & ~FLAG_B & 0xFF

    def state(self) -> dict:
        return {"a": self.a, "x": self.x, "y": self.y, "sp": self.sp,
                "pc": self.pc, "p": self.p | FLAG_U}

    # -- bus helpers -------------------------------------------------------
    def read(self, addr: int) -> int:
        return self.bus.read(addr & 0xFFFF)

    def write(self, addr: int, v: int) -> None:
        self.bus.write(addr & 0xFFFF, v & 0xFF)

    def read16(self, addr: int) -> int:
        return self.read(addr) | (self.read((addr + 1) & 0xFFFF) << 8)

    def read16_zp(self, zp: int) -> int:
        return self.read(zp & 0xFF) | (self.read((zp + 1) & 0xFF) << 8)

    def push(self, v: int) -> None:
        self.write(0x100 | self.sp, v)
        self.sp = (self.sp - 1) & 0xFF

    def pull(self) -> int:
        self.sp = (self.sp + 1) & 0xFF
        return self.read(0x100 | self.sp)

    def fetch(self) -> int:
        v = self.read(self.pc)
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def fetch16(self) -> int:
        lo = self.fetch()
        return lo | (self.fetch() << 8)

    # -- flags -------------------------------------------------------------
    def nz(self, v: int) -> int:
        p = self.p & ~(FLAG_N | FLAG_Z)
        if v == 0:
            p |= FLAG_Z
        p |= v & FLAG_N
        self.p = p
        return v

    # -- control -----------------------------------------------------------
    def reset(self) -> None:
        self.sp = (self.sp - 3) & 0xFF
        self.p = (self.p | FLAG_I | FLAG_U) & ~FLAG_D
        self.pc = self.read16(0xFFFC)
        self.cycles += 7

    def irq(self) -> bool:
        if self.p & FLAG_I:
            return False
        self._interrupt(0xFFFE, brk=False)
        return True

    def nmi(self) -> None:
        self._interrupt(0xFFFA, brk=False)

    def _interrupt(self, vector: int, brk: bool) -> None:
        self.push(self.pc >> 8)
        self.push(self.pc & 0xFF)
        p = self.p | FLAG_U
        p = p | FLAG_B if brk else p & ~FLAG_B
        self.push(p)
        self.p = (self.p | FLAG_I) & ~FLAG_D   # 65C02 clears D on interrupt
        self.pc = self.read16(vector)
        self.cycles += 7

    def step(self) -> int:
        """Execute one instruction; return the cycles it took."""
        pc = self.pc
        op = self.fetch()
        fn = self._ops[op]
        if fn is None:
            if self.strict:
                self.pc = pc
                raise UndefinedOpcode(pc, op)
            size, cyc = _UNDEF_NOPS[op]
            self.pc = (pc + size) & 0xFFFF
            self.cycles += cyc
            return cyc
        cyc = fn()
        self.cycles += cyc
        return cyc

    # -- arithmetic --------------------------------------------------------
    def adc(self, m: int) -> int:
        """Returns the extra cycle decimal mode costs on the 65C02."""
        a = self.a
        c = self.p & FLAG_C
        if not self.p & FLAG_D:
            r = a + m + c
            v = (~(a ^ m) & (a ^ r)) & 0x80
            self.p = (self.p & ~(FLAG_C | FLAG_V)) | (FLAG_C if r > 0xFF else 0) | (FLAG_V if v else 0)
            self.a = self.nz(r & 0xFF)
            return 0
        lo = (a & 0x0F) + (m & 0x0F) + c
        if lo > 0x09:
            lo += 0x06
        hi = (a >> 4) + (m >> 4) + (1 if lo > 0x0F else 0)
        # V is computed from the binary-adjusted intermediate, as the CMOS part does.
        bin_ = ((hi << 4) | (lo & 0x0F)) & 0xFF
        v = (~(a ^ m) & (a ^ bin_)) & 0x80
        if hi > 0x09:
            hi += 0x06
        r = ((hi << 4) | (lo & 0x0F)) & 0xFF
        self.p = (self.p & ~(FLAG_C | FLAG_V)) | (FLAG_C if hi > 0x0F else 0) | (FLAG_V if v else 0)
        self.a = self.nz(r)
        return 1

    def sbc(self, m: int) -> int:
        a = self.a
        borrow = 0 if self.p & FLAG_C else 1
        r = a - m - borrow
        v = ((a ^ m) & (a ^ r)) & 0x80
        carry = r >= 0
        if not self.p & FLAG_D:
            self.p = (self.p & ~(FLAG_C | FLAG_V)) | (FLAG_C if carry else 0) | (FLAG_V if v else 0)
            self.a = self.nz(r & 0xFF)
            return 0
        lo = (a & 0x0F) - (m & 0x0F) - borrow
        res = a - m - borrow
        if res < 0:
            res -= 0x60
        if lo < 0:
            res -= 0x06
        self.p = (self.p & ~(FLAG_C | FLAG_V)) | (FLAG_C if carry else 0) | (FLAG_V if v else 0)
        self.a = self.nz(res & 0xFF)
        return 1

    def cmp(self, reg: int, m: int) -> None:
        r = reg - m
        self.p = (self.p & ~FLAG_C) | (FLAG_C if r >= 0 else 0)
        self.nz(r & 0xFF)


def _build_table(c: CPU):
    ops = [None] * 256

    # ---- addressing modes: each returns (address, page_crossed) ----------
    def zp():
        return c.fetch(), False

    def zpx():
        return (c.fetch() + c.x) & 0xFF, False

    def zpy():
        return (c.fetch() + c.y) & 0xFF, False

    def ab():
        return c.fetch16(), False

    def abx():
        base = c.fetch16()
        ea = (base + c.x) & 0xFFFF
        return ea, (base ^ ea) & 0xFF00 != 0

    def aby():
        base = c.fetch16()
        ea = (base + c.y) & 0xFFFF
        return ea, (base ^ ea) & 0xFF00 != 0

    def izx():
        return c.read16_zp(c.fetch() + c.x), False

    def izy():
        base = c.read16_zp(c.fetch())
        ea = (base + c.y) & 0xFFFF
        return ea, (base ^ ea) & 0xFF00 != 0

    def izp():
        return c.read16_zp(c.fetch()), False

    modes = {"zp": zp, "zpx": zpx, "zpy": zpy, "abs": ab, "absx": abx,
             "absy": aby, "izx": izx, "izy": izy, "izp": izp}

    def define(op, fn):
        assert ops[op] is None, f"opcode {op:02X} defined twice"
        ops[op] = fn

    # ---- loads/ALU with read operand ------------------------------------
    def read_op(op, mode, base, pagecross, action):
        if mode == "imm":
            def fn():
                return base + (action(c.fetch()) or 0)
        else:
            m = modes[mode]

            def fn():
                ea, crossed = m()
                extra = action(c.read(ea)) or 0
                return base + extra + (1 if pagecross and crossed else 0)
        define(op, fn)

    def lda(v):
        c.a = c.nz(v)

    def ldx(v):
        c.x = c.nz(v)

    def ldy(v):
        c.y = c.nz(v)

    def ora(v):
        c.a = c.nz(c.a | v)

    def and_(v):
        c.a = c.nz(c.a & v)

    def eor(v):
        c.a = c.nz(c.a ^ v)

    def cmp_a(v):
        c.cmp(c.a, v)

    def cpx(v):
        c.cmp(c.x, v)

    def cpy(v):
        c.cmp(c.y, v)

    def bit(v):
        p = c.p & ~(FLAG_N | FLAG_V | FLAG_Z)
        if (c.a & v) == 0:
            p |= FLAG_Z
        c.p = p | (v & (FLAG_N | FLAG_V))

    def bit_imm(v):
        c.p = (c.p & ~FLAG_Z) | (FLAG_Z if (c.a & v) == 0 else 0)

    group = [
        # (action, imm, zp, zpx, abs, absx, absy, izx, izy, izp)
        (ora, 0x09, 0x05, 0x15, 0x0D, 0x1D, 0x19, 0x01, 0x11, 0x12),
        (and_, 0x29, 0x25, 0x35, 0x2D, 0x3D, 0x39, 0x21, 0x31, 0x32),
        (eor, 0x49, 0x45, 0x55, 0x4D, 0x5D, 0x59, 0x41, 0x51, 0x52),
        (c.adc, 0x69, 0x65, 0x75, 0x6D, 0x7D, 0x79, 0x61, 0x71, 0x72),
        (lda, 0xA9, 0xA5, 0xB5, 0xAD, 0xBD, 0xB9, 0xA1, 0xB1, 0xB2),
        (cmp_a, 0xC9, 0xC5, 0xD5, 0xCD, 0xDD, 0xD9, 0xC1, 0xD1, 0xD2),
        (c.sbc, 0xE9, 0xE5, 0xF5, 0xED, 0xFD, 0xF9, 0xE1, 0xF1, 0xF2),
    ]
    for act, imm, z, zx, a_, ax, ay, ix, iy, ip in group:
        read_op(imm, "imm", 2, False, act)
        read_op(z, "zp", 3, False, act)
        read_op(zx, "zpx", 4, False, act)
        read_op(a_, "abs", 4, False, act)
        read_op(ax, "absx", 4, True, act)
        read_op(ay, "absy", 4, True, act)
        read_op(ix, "izx", 6, False, act)
        read_op(iy, "izy", 5, True, act)
        read_op(ip, "izp", 5, False, act)

    read_op(0xA2, "imm", 2, False, ldx)
    read_op(0xA6, "zp", 3, False, ldx)
    read_op(0xB6, "zpy", 4, False, ldx)
    read_op(0xAE, "abs", 4, False, ldx)
    read_op(0xBE, "absy", 4, True, ldx)
    read_op(0xA0, "imm", 2, False, ldy)
    read_op(0xA4, "zp", 3, False, ldy)
    read_op(0xB4, "zpx", 4, False, ldy)
    read_op(0xAC, "abs", 4, False, ldy)
    read_op(0xBC, "absx", 4, True, ldy)
    read_op(0xE0, "imm", 2, False, cpx)
    read_op(0xE4, "zp", 3, False, cpx)
    read_op(0xEC, "abs", 4, False, cpx)
    read_op(0xC0, "imm", 2, False, cpy)
    read_op(0xC4, "zp", 3, False, cpy)
    read_op(0xCC, "abs", 4, False, cpy)
    read_op(0x89, "imm", 2, False, bit_imm)
    read_op(0x24, "zp", 3, False, bit)
    read_op(0x34, "zpx", 4, False, bit)
    read_op(0x2C, "abs", 4, False, bit)
    read_op(0x3C, "absx", 4, True, bit)

    # ---- stores ----------------------------------------------------------
    def store(op, mode, cyc, src):
        m = modes[mode]

        def fn():
            ea, _ = m()
            c.write(ea, src())
            return cyc
        define(op, fn)

    A = lambda: c.a  # noqa: E731
    X = lambda: c.x  # noqa: E731
    Y = lambda: c.y  # noqa: E731
    Z = lambda: 0    # noqa: E731
    for op, mode, cyc in ((0x85, "zp", 3), (0x95, "zpx", 4), (0x8D, "abs", 4),
                          (0x9D, "absx", 5), (0x99, "absy", 5), (0x81, "izx", 6),
                          (0x91, "izy", 6), (0x92, "izp", 5)):
        store(op, mode, cyc, A)
    for op, mode, cyc in ((0x86, "zp", 3), (0x96, "zpy", 4), (0x8E, "abs", 4)):
        store(op, mode, cyc, X)
    for op, mode, cyc in ((0x84, "zp", 3), (0x94, "zpx", 4), (0x8C, "abs", 4)):
        store(op, mode, cyc, Y)
    for op, mode, cyc in ((0x64, "zp", 3), (0x74, "zpx", 4), (0x9C, "abs", 4),
                          (0x9E, "absx", 5)):
        store(op, mode, cyc, Z)

    # ---- read-modify-write ----------------------------------------------
    def asl(v):
        c.p = (c.p & ~FLAG_C) | (FLAG_C if v & 0x80 else 0)
        return c.nz((v << 1) & 0xFF)

    def lsr(v):
        c.p = (c.p & ~FLAG_C) | (v & FLAG_C)
        return c.nz(v >> 1)

    def rol(v):
        r = ((v << 1) | (c.p & FLAG_C)) & 0xFF
        c.p = (c.p & ~FLAG_C) | (FLAG_C if v & 0x80 else 0)
        return c.nz(r)

    def ror(v):
        r = (v >> 1) | (0x80 if c.p & FLAG_C else 0)
        c.p = (c.p & ~FLAG_C) | (v & FLAG_C)
        return c.nz(r)

    def inc(v):
        return c.nz((v + 1) & 0xFF)

    def dec(v):
        return c.nz((v - 1) & 0xFF)

    def rmw(op, mode, cyc, action, pagecross=False):
        m = modes[mode]

        def fn():
            ea, crossed = m()
            c.write(ea, action(c.read(ea)))
            return cyc + (1 if pagecross and crossed else 0)
        define(op, fn)

    def rmw_acc(op, action):
        def fn():
            c.a = action(c.a)
            return 2
        define(op, fn)

    for act, acc, z, zx, a_, ax in ((asl, 0x0A, 0x06, 0x16, 0x0E, 0x1E),
                                    (lsr, 0x4A, 0x46, 0x56, 0x4E, 0x5E),
                                    (rol, 0x2A, 0x26, 0x36, 0x2E, 0x3E),
                                    (ror, 0x6A, 0x66, 0x76, 0x6E, 0x7E)):
        rmw_acc(acc, act)
        rmw(z, "zp", 5, act)
        rmw(zx, "zpx", 6, act)
        rmw(a_, "abs", 6, act)
        rmw(ax, "absx", 6, act, pagecross=True)
    rmw_acc(0x1A, inc)
    rmw_acc(0x3A, dec)
    rmw(0xE6, "zp", 5, inc)
    rmw(0xF6, "zpx", 6, inc)
    rmw(0xEE, "abs", 6, inc)
    rmw(0xFE, "absx", 7, inc)
    rmw(0xC6, "zp", 5, dec)
    rmw(0xD6, "zpx", 6, dec)
    rmw(0xCE, "abs", 6, dec)
    rmw(0xDE, "absx", 7, dec)

    def tsb(v):
        c.p = (c.p & ~FLAG_Z) | (FLAG_Z if (c.a & v) == 0 else 0)
        return v | c.a

    def trb(v):
        c.p = (c.p & ~FLAG_Z) | (FLAG_Z if (c.a & v) == 0 else 0)
        return v & ~c.a & 0xFF

    rmw(0x04, "zp", 5, tsb)
    rmw(0x0C, "abs", 6, tsb)
    rmw(0x14, "zp", 5, trb)
    rmw(0x1C, "abs", 6, trb)

    # ---- branches --------------------------------------------------------
    def branch(op, cond):
        def fn():
            off = c.fetch()
            if not cond():
                return 2
            if off & 0x80:
                off -= 0x100
            old = c.pc
            c.pc = (c.pc + off) & 0xFFFF
            return 3 + (1 if (old ^ c.pc) & 0xFF00 else 0)
        define(op, fn)

    branch(0x10, lambda: not c.p & FLAG_N)
    branch(0x30, lambda: c.p & FLAG_N)
    branch(0x50, lambda: not c.p & FLAG_V)
    branch(0x70, lambda: c.p & FLAG_V)
    branch(0x90, lambda: not c.p & FLAG_C)
    branch(0xB0, lambda: c.p & FLAG_C)
    branch(0xD0, lambda: not c.p & FLAG_Z)
    branch(0xF0, lambda: c.p & FLAG_Z)
    branch(0x80, lambda: True)

    # ---- jumps and subroutines ------------------------------------------
    def jmp_abs():
        c.pc = c.fetch16()
        return 3

    def jmp_ind():
        c.pc = c.read16(c.fetch16())   # no page-wrap bug on the 65C02
        return 6

    def jmp_absx_ind():
        c.pc = c.read16((c.fetch16() + c.x) & 0xFFFF)
        return 6

    def jsr():
        target = c.fetch16()
        ret = (c.pc - 1) & 0xFFFF
        c.push(ret >> 8)
        c.push(ret & 0xFF)
        c.pc = target
        return 6

    def rts():
        lo = c.pull()
        c.pc = ((c.pull() << 8) | lo) + 1 & 0xFFFF
        return 6

    def rti():
        c.set_p(c.pull())
        lo = c.pull()
        c.pc = (c.pull() << 8) | lo
        return 6

    def brk():
        c.pc = (c.pc + 1) & 0xFFFF       # BRK skips its signature byte
        c._interrupt(0xFFFE, brk=True)
        return 0                          # _interrupt counted the 7

    define(0x4C, jmp_abs)
    define(0x6C, jmp_ind)
    define(0x7C, jmp_absx_ind)
    define(0x20, jsr)
    define(0x60, rts)
    define(0x40, rti)
    define(0x00, brk)

    if c.variant == "wdc65c02":
        for bit in range(8):
            mask = 1 << bit

            def rmb(mask=mask):
                ea = c.fetch()
                c.write(ea, c.read(ea) & ~mask)
                return 5

            def smb(mask=mask):
                ea = c.fetch()
                c.write(ea, c.read(ea) | mask)
                return 5

            def make_bb(mask, set_):
                def fn():
                    v = c.read(c.fetch())
                    off = c.fetch()
                    if bool(v & mask) != set_:
                        return 5
                    if off & 0x80:
                        off -= 0x100
                    old = c.pc
                    c.pc = (c.pc + off) & 0xFFFF
                    return 6 + (1 if (old ^ c.pc) & 0xFF00 else 0)
                return fn

            define(0x07 | (bit << 4), rmb)
            define(0x87 | (bit << 4), smb)
            define(0x0F | (bit << 4), make_bb(mask, False))
            define(0x8F | (bit << 4), make_bb(mask, True))

    # ---- stack -----------------------------------------------------------
    def op2(op, body, cyc):
        def fn():
            body()
            return cyc
        define(op, fn)

    op2(0x48, lambda: c.push(c.a), 3)
    op2(0x08, lambda: c.push(c.get_p()), 3)
    op2(0xDA, lambda: c.push(c.x), 3)
    op2(0x5A, lambda: c.push(c.y), 3)

    def pla():
        c.a = c.nz(c.pull())

    def plx():
        c.x = c.nz(c.pull())

    def ply():
        c.y = c.nz(c.pull())

    op2(0x68, pla, 4)
    op2(0x28, lambda: c.set_p(c.pull()), 4)
    op2(0xFA, plx, 4)
    op2(0x7A, ply, 4)

    # ---- implied ---------------------------------------------------------
    def setflag(op, mask, on):
        def body():
            c.p = (c.p | mask) if on else (c.p & ~mask)
        op2(op, body, 2)

    setflag(0x18, FLAG_C, False)
    setflag(0x38, FLAG_C, True)
    setflag(0x58, FLAG_I, False)
    setflag(0x78, FLAG_I, True)
    setflag(0xB8, FLAG_V, False)
    setflag(0xD8, FLAG_D, False)
    setflag(0xF8, FLAG_D, True)

    def tax():
        c.x = c.nz(c.a)

    def tay():
        c.y = c.nz(c.a)

    def txa():
        c.a = c.nz(c.x)

    def tya():
        c.a = c.nz(c.y)

    def tsx():
        c.x = c.nz(c.sp)

    def txs():
        c.sp = c.x

    def inx():
        c.x = c.nz((c.x + 1) & 0xFF)

    def iny():
        c.y = c.nz((c.y + 1) & 0xFF)

    def dex():
        c.x = c.nz((c.x - 1) & 0xFF)

    def dey():
        c.y = c.nz((c.y - 1) & 0xFF)

    for op, body in ((0xAA, tax), (0xA8, tay), (0x8A, txa), (0x98, tya),
                     (0xBA, tsx), (0x9A, txs), (0xE8, inx), (0xC8, iny),
                     (0xCA, dex), (0x88, dey), (0xEA, lambda: None)):
        op2(op, body, 2)

    return ops


# Opcodes OpenII firmware may contain: every opcode this core defines.
def legal_opcodes() -> frozenset[int]:
    """The enhanced IIe's 65C02 (never the wdc65c02 test variant)."""
    class _NullBus:
        def read(self, a):
            return 0

        def write(self, a, v):
            pass
    cpu = CPU(_NullBus())
    return frozenset(i for i, fn in enumerate(cpu._ops) if fn is not None)


# Operand size per legal opcode, for listing checks and disassembly.
_ONE_BYTE = frozenset([
    0x0A, 0x2A, 0x4A, 0x6A, 0x1A, 0x3A,                    # accumulator
    0x08, 0x28, 0x48, 0x68, 0xDA, 0x5A, 0xFA, 0x7A,        # stack
    0x18, 0x38, 0x58, 0x78, 0xB8, 0xD8, 0xF8,              # flags
    0xAA, 0xA8, 0x8A, 0x98, 0xBA, 0x9A, 0xE8, 0xC8, 0xCA, 0x88, 0xEA,
    0x40, 0x60,
])


def instruction_sizes() -> dict[int, int]:
    """Bytes per legal opcode.  BRK is given 2: the CPU skips the byte after it."""
    sizes = {}
    for op in legal_opcodes():
        lo = op & 0x0F
        if op in _ONE_BYTE:
            sizes[op] = 1
        elif op == 0x20 or lo in (0x0C, 0x0D, 0x0E) or (lo == 0x09 and op & 0x10):
            sizes[op] = 3
        else:
            sizes[op] = 2
    return sizes
