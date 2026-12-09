"""65C02 opcode table (mnemonic, addressing mode) and a small disassembler.

Independent of cpu65c02.py on purpose: tests/unit/test_cpu.py checks the two
agree on which opcodes exist and how long they are, so a slip in one shows up
as a disagreement rather than passing in both.
"""

from __future__ import annotations

# mode -> operand bytes
MODE_LEN = {"imp": 0, "acc": 0, "imm": 1, "zp": 1, "zpx": 1, "zpy": 1, "izx": 1,
            "izy": 1, "izp": 1, "rel": 1, "abs": 2, "absx": 2, "absy": 2,
            "ind": 2, "iax": 2}

_ALU = {"ORA": 0x00, "AND": 0x20, "EOR": 0x40, "ADC": 0x60, "STA": 0x80,
        "LDA": 0xA0, "CMP": 0xC0, "SBC": 0xE0}
_ALU_MODES = {0x01: "izx", 0x05: "zp", 0x09: "imm", 0x0D: "abs", 0x11: "izy",
              0x12: "izp", 0x15: "zpx", 0x19: "absy", 0x1D: "absx"}

OPCODES: dict[int, tuple[str, str]] = {}
for _m, _base in _ALU.items():
    for _off, _mode in _ALU_MODES.items():
        if _m == "STA" and _mode == "imm":
            continue
        OPCODES[_base + _off] = (_m, _mode)

for _m, _base in {"ASL": 0x00, "ROL": 0x20, "LSR": 0x40, "ROR": 0x60}.items():
    OPCODES[_base + 0x0A] = (_m, "acc")
    OPCODES[_base + 0x06] = (_m, "zp")
    OPCODES[_base + 0x16] = (_m, "zpx")
    OPCODES[_base + 0x0E] = (_m, "abs")
    OPCODES[_base + 0x1E] = (_m, "absx")

OPCODES.update({
    0xE6: ("INC", "zp"), 0xF6: ("INC", "zpx"), 0xEE: ("INC", "abs"), 0xFE: ("INC", "absx"),
    0x1A: ("INC", "acc"),
    0xC6: ("DEC", "zp"), 0xD6: ("DEC", "zpx"), 0xCE: ("DEC", "abs"), 0xDE: ("DEC", "absx"),
    0x3A: ("DEC", "acc"),
    0xA2: ("LDX", "imm"), 0xA6: ("LDX", "zp"), 0xB6: ("LDX", "zpy"), 0xAE: ("LDX", "abs"),
    0xBE: ("LDX", "absy"),
    0xA0: ("LDY", "imm"), 0xA4: ("LDY", "zp"), 0xB4: ("LDY", "zpx"), 0xAC: ("LDY", "abs"),
    0xBC: ("LDY", "absx"),
    0x86: ("STX", "zp"), 0x96: ("STX", "zpy"), 0x8E: ("STX", "abs"),
    0x84: ("STY", "zp"), 0x94: ("STY", "zpx"), 0x8C: ("STY", "abs"),
    0x64: ("STZ", "zp"), 0x74: ("STZ", "zpx"), 0x9C: ("STZ", "abs"), 0x9E: ("STZ", "absx"),
    0xE0: ("CPX", "imm"), 0xE4: ("CPX", "zp"), 0xEC: ("CPX", "abs"),
    0xC0: ("CPY", "imm"), 0xC4: ("CPY", "zp"), 0xCC: ("CPY", "abs"),
    0x89: ("BIT", "imm"), 0x24: ("BIT", "zp"), 0x34: ("BIT", "zpx"), 0x2C: ("BIT", "abs"),
    0x3C: ("BIT", "absx"),
    0x04: ("TSB", "zp"), 0x0C: ("TSB", "abs"), 0x14: ("TRB", "zp"), 0x1C: ("TRB", "abs"),
    0x10: ("BPL", "rel"), 0x30: ("BMI", "rel"), 0x50: ("BVC", "rel"), 0x70: ("BVS", "rel"),
    0x90: ("BCC", "rel"), 0xB0: ("BCS", "rel"), 0xD0: ("BNE", "rel"), 0xF0: ("BEQ", "rel"),
    0x80: ("BRA", "rel"),
    0x4C: ("JMP", "abs"), 0x6C: ("JMP", "ind"), 0x7C: ("JMP", "iax"), 0x20: ("JSR", "abs"),
    0x60: ("RTS", "imp"), 0x40: ("RTI", "imp"), 0x00: ("BRK", "imm"),
    0x48: ("PHA", "imp"), 0x08: ("PHP", "imp"), 0xDA: ("PHX", "imp"), 0x5A: ("PHY", "imp"),
    0x68: ("PLA", "imp"), 0x28: ("PLP", "imp"), 0xFA: ("PLX", "imp"), 0x7A: ("PLY", "imp"),
    0x18: ("CLC", "imp"), 0x38: ("SEC", "imp"), 0x58: ("CLI", "imp"), 0x78: ("SEI", "imp"),
    0xB8: ("CLV", "imp"), 0xD8: ("CLD", "imp"), 0xF8: ("SED", "imp"),
    0xAA: ("TAX", "imp"), 0xA8: ("TAY", "imp"), 0x8A: ("TXA", "imp"), 0x98: ("TYA", "imp"),
    0xBA: ("TSX", "imp"), 0x9A: ("TXS", "imp"), 0xE8: ("INX", "imp"), 0xC8: ("INY", "imp"),
    0xCA: ("DEX", "imp"), 0x88: ("DEY", "imp"), 0xEA: ("NOP", "imp"),
})

ZP_MODES = frozenset({"zp", "zpx", "zpy", "izx", "izy", "izp"})
ABS_MODES = frozenset({"abs", "absx", "absy", "ind", "iax"})


def length(op: int) -> int:
    return 1 + MODE_LEN[OPCODES[op][1]]


def operand_address(op: int, operand: bytes) -> int | None:
    """The base address an instruction names, or None for imm/rel/implied."""
    mode = OPCODES[op][1]
    if mode in ZP_MODES:
        return operand[0]
    if mode in ABS_MODES:
        return operand[0] | (operand[1] << 8)
    return None


def disassemble(read, pc: int, count: int = 1) -> list[str]:
    out = []
    for _ in range(count):
        op = read(pc)
        if op not in OPCODES:
            out.append(f"{pc:04X}  {op:02X}        ???")
            pc = (pc + 1) & 0xFFFF
            continue
        mn, mode = OPCODES[op]
        n = MODE_LEN[mode]
        b = [read((pc + 1 + i) & 0xFFFF) for i in range(n)]
        v = b[0] | (b[1] << 8) if n == 2 else (b[0] if n == 1 else 0)
        fmt = {"imp": "", "acc": "", "imm": f"#${v:02X}", "zp": f"${v:02X}",
               "zpx": f"${v:02X},X", "zpy": f"${v:02X},Y", "izx": f"(${v:02X},X)",
               "izy": f"(${v:02X}),Y", "izp": f"(${v:02X})",
               "rel": f"${(pc + 2 + (v - 256 if v & 0x80 else v)) & 0xFFFF:04X}",
               "abs": f"${v:04X}", "absx": f"${v:04X},X", "absy": f"${v:04X},Y",
               "ind": f"(${v:04X})", "iax": f"(${v:04X},X)"}[mode]
        raw = " ".join(f"{x:02X}" for x in [op] + b)
        out.append(f"{pc:04X}  {raw:<9} {mn} {fmt}".rstrip())
        pc = (pc + 1 + n) & 0xFFFF
    return out
