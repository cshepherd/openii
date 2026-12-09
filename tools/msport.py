#!/usr/bin/env python3
"""Mechanical translation of Microsoft's BASIC-M6502 (MACRO-10) to Merlin32.

Input:  third_party/BASIC-M6502/m6502.asm (MIT, Copyright (c) Microsoft Corp.)
Output: build/msport/zp.s     zero-page and page-1 locations, as EQUs
        build/msport/basic.s  the code and tables from ROMLOC on

The conditionals are resolved for the configuration the source itself selects
(REALIO=4, Apple), with the switches in SWITCHES set as the source's own
options allow.  Nothing else is changed: this is the seed that src/basic/ was
made from, and `--diff` shows OpenII's changes against it.

    python3 tools/msport.py            # write build/msport/
    python3 tools/msport.py --diff     # diff build/msport/ against src/basic/

What the translator knows about MACRO-10 is only what this one file uses:
  conditionals IFE/IFN/IF1/IF2 with <...> bodies that nest and span lines;
  the macros DEFINEd at the top of the file (expanded here by name, their
  bodies are not interpreted); REPEAT; RADIX (the math package is octal);
  ^O / ^D / trailing-point numbers; "c" character values; <> as parentheses;
  & (and) and ! (or).  Merlin32 evaluates left to right, so every binary
  operation is emitted inside {}.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "third_party" / "BASIC-M6502" / "m6502.asm"
OUT = REPO / "build" / "msport"

MNEMONICS = set("""ADC AND ASL BCC BCS BEQ BIT BMI BNE BPL BRK BVC BVS CLC CLD CLI CLV CMP CPX
CPY DEC DEX DEY EOR INC INX INY JMP JSR LDA LDX LDY LSR NOP ORA PHA PHP PLA PLP ROL ROR RTI
RTS SBC SEC SED SEI STA STX STY TAX TAY TSX TXA TXS TYA""".split())
IMPLIED = set("BRK CLC CLD CLI CLV DEX DEY INX INY NOP PHA PHP PLA PLP RTI RTS SEC SED SEI TAX TAY TSX TXA TXS TYA".split())
BRANCHES = set("BCC BCS BEQ BMI BNE BPL BVC BVS".split())
ACCUM = set("ASL LSR ROL ROR".split())


class PortError(Exception):
    pass


# ----------------------------------------------------------------- stage 1
# Text level: comments, COMMENT blocks, conditionals, DEFINE bodies.

@dataclass
class Line:
    n: int                  # source line number
    code: str               # code text (conditionals resolved)
    comment: str            # the source comment, without ';'


def split_comment(text: str) -> tuple[str, str]:
    q = False
    for i, ch in enumerate(text):
        if ch == '"':
            q = not q
        elif ch == ";" and not q:
            return text[:i], text[i + 1:]
    return text, ""


_COND = re.compile(r"(?i)\b(IFE|IFN)\s+|\b(IF1|IF2)\s*,\s*<|\bIFNDEF\s+\w+\s*,\s*<|\bDEFINE\b")


def cond_expr(text: str, i: int) -> tuple[str, int]:
    """From i, the condition up to the ',' at bracket depth 0 and the '<'
    after it.  Returns (expression, index after the '<')."""
    depth = 0
    for j in range(i, len(text)):
        ch = text[j]
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == "," and depth == 0:
            k = j + 1
            while k < len(text) and text[k] in " \t":
                k += 1
            if k < len(text) and text[k] == "<":
                return text[i:j], k + 1
            break
    raise PortError(f"conditional without ,< : {text!r}")


class Preprocessor:
    """Resolves conditionals; drops DEFINE bodies (macros are expanded by name
    in stage 2).  Evaluation of IFE/IFN conditions needs the constants
    assigned so far, so stage 2 is driven line by line from here."""

    def __init__(self, evaluator):
        self.ev = evaluator
        # frame: [active, paren_depth, kind]
        self.stack: list[list] = []

    def active(self) -> bool:
        return all(f[0] for f in self.stack)

    def feed(self, text: str) -> str:
        """Return the active code characters of one line's code part."""
        out = []
        i = 0
        while i < len(text):
            ch = text[i]
            in_define = any(f[2] == "define" for f in self.stack)
            if ch == '"' and not in_define:     # copy a quoted run verbatim
                j = text.find('"', i + 1)
                j = len(text) - 1 if j < 0 else j
                if self.active():
                    out.append(text[i:j + 1])
                i = j + 1
                continue
            m = _COND.match(text, i) if (ch.isalpha() and (i == 0 or not (text[i - 1].isalnum()))) else None
            if m:
                tok = m.group(0)
                if tok == "DEFINE":
                    # DEFINE NAME (args),<body>  -- skip the body entirely
                    k = text.find("<", i)
                    if k < 0:
                        raise PortError(f"DEFINE without body on one line: {text!r}")
                    self.stack.append([False, 0, "define"])
                    i = k + 1
                    continue
                if m.group(1):
                    expr, after = cond_expr(text, m.end())
                    cond = self.ev.const(expr) if self.active() else 0
                    on = (cond == 0) if m.group(1).upper() == "IFE" else (cond != 0)
                    self.stack.append([on, 0, "cond"])
                    i = after
                    continue
                if m.group(2):
                    on = m.group(2) == "IF2"    # one pass: emit the IF2 parts once
                else:                           # IFNDEF START: never needed
                    on = False
                self.stack.append([on, 0, "cond"])
                i = m.end()
                continue
            if ch == "<":
                if self.stack:
                    self.stack[-1][1] += 1
                if self.active():
                    out.append(ch)
                i += 1
                continue
            if ch == ">":
                if self.stack and self.stack[-1][1] == 0:
                    self.stack.pop()            # closes a conditional or DEFINE
                    i += 1
                    continue
                if self.stack:
                    self.stack[-1][1] -= 1
                if self.active():
                    out.append(ch)
                i += 1
                continue
            if self.active():
                out.append(ch)
            i += 1
        return "".join(out)


# ----------------------------------------------------------------- expressions

_TOK = re.compile(r"""
    \s*(?:
      (?P<num>\^[OoDd][0-7]+|\^[Dd][0-9]+|[0-9]+\.?)
    | (?P<chr>"[^"]")
    | (?P<sym>[A-Za-z$%][A-Za-z0-9$%.]*)
    | (?P<op>[-+*/&!<>()])
    )""", re.X)


class Evaluator:
    def __init__(self):
        self.radix = 10
        self.consts: dict[str, int] = {}
        self.multi: set[str] = set()     # assigned more than once: fold, never EQU
        # Names that are locations (zero-page labels and aliases of them):
        # never folded to numbers, so that moving a location moves every use.
        self.addr: set[str] = set()

    def number(self, t: str) -> int:
        if t[0] == "^":
            return int(t[2:], 8 if t[1] in "Oo" else 10)
        if t.endswith("."):
            return int(t[:-1], 10)
        # MACRO-10 accumulates digit by digit (value*radix + digit), so an 8
        # in octal is 8: the math package's "8*ADDPRC+230" relies on it.
        v = 0
        for d in t:
            v = v * self.radix + int(d)
        return v

    def tokens(self, s: str):
        pos, out = 0, []
        s = s.strip()
        while pos < len(s):
            m = _TOK.match(s, pos)
            if not m or m.end() == pos:
                raise PortError(f"cannot read expression {s!r} at {s[pos:]!r}")
            pos = m.end()
            kind = m.lastgroup
            out.append((kind, m.group(kind)))
        return out

    # recursive descent with MACRO-10 precedence: unary, * /, + -, &, !
    def parse(self, s: str):
        toks = self.tokens(s)
        self._t, self._i = toks, 0
        node = self._or()
        if self._i != len(toks):
            raise PortError(f"trailing tokens in {s!r}")
        return node

    def _peek(self):
        return self._t[self._i] if self._i < len(self._t) else (None, None)

    def _take(self):
        t = self._t[self._i]
        self._i += 1
        return t

    def _bin(self, sub, ops):
        node = sub()
        while self._peek()[0] == "op" and self._peek()[1] in ops:
            op = self._take()[1]
            node = ("bin", op, node, sub())
        return node

    def _or(self):
        return self._bin(self._and, "!")

    def _and(self):
        return self._bin(self._add, "&")

    def _add(self):
        return self._bin(self._mul, "+-")

    def _mul(self):
        return self._bin(self._unary, "*/")

    def _unary(self):
        k, v = self._peek()
        if k == "op" and v == "-":
            self._take()
            return ("neg", self._unary())
        if k == "op" and v == "+":
            self._take()
            return self._unary()
        if k == "op" and v in "<(":
            self._take()
            node = self._or()
            if self._peek()[1] not in (">", ")"):
                raise PortError("unbalanced <>")
            self._take()
            return ("paren", node)
        if k == "num":
            self._take()
            return ("num", self.number(v))
        if k == "chr":
            self._take()
            return ("num", ord(v[1]))
        if k == "sym":
            self._take()
            return ("sym", v.upper()[:6])    # MACRO-10: case-blind, six significant characters
        raise PortError(f"unexpected {v!r}")

    def value(self, node):
        """Integer value, or None if a label is involved."""
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "sym":
            return self.consts.get(node[1])
        if kind == "paren":
            return self.value(node[1])
        if kind == "neg":
            v = self.value(node[1])
            return None if v is None else -v
        _, op, a, b = node
        x, y = self.value(a), self.value(b)
        if x is None or y is None:
            return None
        return {"+": x + y, "-": x - y, "*": x * y, "/": int(x / y) if y else 0,
                "&": x & y, "!": x | y}[op]

    def const(self, s: str) -> int:
        v = self.value(self.parse(s))
        if v is None:
            raise PortError(f"not a constant: {s!r}")
        return v

    def symbolic(self, node) -> bool:
        """True if the expression names a symbol the output defines once
        (a location, a token, an error code, a switch): such expressions are
        emitted by name, so that changing the definition changes every use.
        Only assembly-time variables (assigned more than once: Q, BUF) fold."""
        kind = node[0]
        if kind == "sym":
            return node[1] in self.consts and node[1] not in self.multi
        if kind in ("paren", "neg"):
            return self.symbolic(node[1])
        if kind == "bin":
            return self.symbolic(node[2]) or self.symbolic(node[3])
        return False

    def merlin(self, s: str, fold: bool = True) -> str:
        node = self.parse(s)
        v = self.value(node)
        if fold and v is not None and not self._is_bare_sym(node) and not self.symbolic(node):
            return fmt(v)
        return self._emit(node)

    @staticmethod
    def _is_bare_sym(node) -> bool:
        while node[0] == "paren":
            node = node[1]
        return node[0] == "sym"

    def _emit(self, node) -> str:
        kind = node[0]
        if kind == "num":
            return fmt(node[1])
        if kind == "sym":
            name = node[1]
            if name in self.multi and name in self.consts:
                return fmt(self.consts[name])
            return msym(name)
        if kind == "paren":
            return self._emit(node[1])
        if kind == "neg":
            v = self.value(node)
            return fmt(v) if v is not None and not self.symbolic(node) else "{0-" + self._emit(node[1]) + "}"
        v = self.value(node)
        if v is not None and not self.symbolic(node):
            return fmt(v)
        _, op, a, b = node
        mop = {"&": "&", "!": ".", "+": "+", "-": "-", "*": "*", "/": "/"}[op]
        return "{" + self._emit(a) + mop + self._emit(b) + "}"


def fmt(v: int) -> str:
    if v < 0:
        v &= 0xFFFF
    return f"${v:02X}" if v < 0x100 else f"${v:04X}"


def msym(name: str) -> str:
    # MACRO-10 allows $ % . in symbols; Merlin32 labels do not.
    return name.replace("$", "_D").replace("%", "_P").replace(".", "_")


# ----------------------------------------------------------------- stage 2

@dataclass
class Out:
    zp: list[str] = field(default_factory=list)
    code: list[str] = field(default_factory=list)


_LABEL = re.compile(r"^\s*([A-Za-z$%][A-Za-z0-9$%.]*)\s*(::?)")
_ASSIGN = re.compile(r"^\s*([A-Za-z$%][A-Za-z0-9$%.]*)\s*(==?)\s*(.*)$")
_STR = re.compile(r'^(DT|DC|DCI|DCE)\s*"([^"]*)"\s*$')


class Translator:
    def __init__(self):
        self.ev = Evaluator()
        self.pp = Preprocessor(self.ev)
        self.out = Out()
        self.zpmode = True          # before ORG ROMLOC: RAM layout only
        self.loc = 0
        self.q = 0                  # the DCI/DCE counter "Q"
        self.uniq = 0
        self.assigned: dict[str, int] = {}

    # -- emit helpers
    def emit(self, label: str, op: str, operand: str, comment: str):
        line = f"{label:<11} {op:<5} {operand}".rstrip()
        if comment:
            line = f"{line:<40} ; {comment.strip()}"
        self.out.code.append(line)

    def zlabel(self, name: str, comment: str):
        self.out.zp.append(f"{msym(name):<11} EQU   {fmt(self.loc)}" + (f"   ; {comment.strip()}" if comment.strip() else ""))
        self.ev.consts[name] = self.loc
        self.ev.addr.add(name)

    # -- sizes, for the zero-page layout
    def size(self, op: str, operand: str) -> int:
        base, mode = split_mnemonic(op)
        if base in IMPLIED or (base in ACCUM and operand.strip() in ("", "A,", "A")):
            return 1
        if mode in ("I", "DY") or base in BRANCHES:
            return 2
        if base in ("JMP", "JSR"):
            return 3
        v = self.ev.value(self.ev.parse(operand.rstrip(",").split(",")[0]))
        return 2 if v is not None and v < 0x100 else 3

    def run(self, lines: list[str]):
        comment_end = None
        for n, raw in enumerate(lines, 1):
            raw = raw.replace("\f", "").rstrip("\n")
            if comment_end:
                if comment_end in raw:
                    comment_end = None
                if self.pp.active():
                    self.out.code.append("* " + raw.replace(comment_end or "*", "").rstrip())
                continue
            code, comment = split_comment(raw)
            m = re.match(r"^\s*COMMENT\s*(\S)", code)
            if m:
                if self.pp.active():
                    comment_end = m.group(1)
                    rest = code[m.end():]
                    if comment_end in rest:
                        comment_end = None
                continue
            text = self.pp.feed(code)
            if not self.pp.active() and not text.strip():
                continue
            try:
                self.statement(text, comment, n)
            except PortError as e:
                raise PortError(f"m6502.asm:{n}: {e}\n    {raw}") from None

    def statement(self, text: str, comment: str, n: int):
        s = text.strip()
        if not s:
            if comment.strip() and not self.zpmode:
                self.out.code.append(f"* {comment.strip()}")
            return
        word = s.split()[0].upper()
        if word in ("TITLE", "SEARCH", "SALL", "PAGE", "XLIST", "LIST", "PURGE", "END", "PRINTX",
                    ".XCREF", ".CREF"):
            return
        if word == "SUBTTL":
            self.out.code += ["", "*" + "-" * 70, "* " + s[6:].strip(), "*" + "-" * 70]
            return
        if word == "RADIX":
            self.ev.radix = int(s.split()[1], 10)
            return
        if s.startswith("$Z::"):
            return
        # assignments  NAME=expr  NAME==expr
        m = _ASSIGN.match(s)
        if m and not s.split()[0].endswith(":"):
            self.assign(m.group(1).upper()[:6], m.group(3), comment)
            return
        # labels
        labels = []
        while True:
            m = _LABEL.match(s)
            if not m:
                break
            labels.append(m.group(1).upper()[:6])
            s = s[m.end():].strip()
        for lab in labels:
            if self.zpmode:
                self.zlabel(lab, comment)
            else:
                self.emit(msym(lab), "", "", "")
        if labels and not self.zpmode and self.out.code[-1].strip() == msym(labels[-1]):
            # keep "LABEL  op" on one line when there is an op
            pass
        if not s:
            if labels and comment and not self.zpmode:
                self.out.code[-1] = f"{self.out.code[-1]:<40} ; {comment.strip()}"
            return
        self.op(s, comment, labels)

    def assign(self, name: str, expr: str, comment: str):
        self.assigned[name] = self.assigned.get(name, 0) + 1
        expr = expr.strip()
        node = self.ev.parse(expr)
        v = self.ev.value(node)
        if name == "Q":
            self.q = v
            self.ev.consts["Q"] = v
            return
        if name in self.ev.multi:
            if v is None:
                raise PortError(f"{name} reassigned to a non-constant")
            self.ev.consts[name] = v
            return
        if v is not None and self.ev.symbolic(node):
            # an alias (INDEX=INDEX1, TXTPTR=CHRGOT+1, ERRBD=ERRLS+2)
            self.ev.consts[name] = v
            self.ev.addr.add(name)
            dest = self.out.zp if self.zpmode else self.out.code
            dest.append(f"{msym(name):<11} EQU   {self.ev.merlin(expr)}" + (f"   ; {comment.strip()}" if comment.strip() else ""))
            return
        if v is not None:
            self.ev.consts[name] = v
            if self.zpmode:
                self.out.zp.append(f"{msym(name):<11} EQU   {fmt(v)}" + (f"   ; {comment.strip()}" if comment.strip() else ""))
            else:
                self.emit(msym(name), "EQU", fmt(v), comment)
        else:
            dest = self.out.zp if self.zpmode else self.out.code
            dest.append(f"{msym(name):<11} EQU   {self.ev.merlin(expr)}" + (f"   ; {comment.strip()}" if comment.strip() else ""))

    # -- operations
    def op(self, s: str, comment: str, labels: list[str]):
        word = re.split(r"[\s(\"]", s, maxsplit=1)[0].upper()
        rest = s[len(word):].strip()
        lab = ""
        if labels and not self.zpmode:
            # fold the label line into this one
            last = self.out.code.pop()
            lab = last.strip()

        def E(op, operand="", c=comment, label=None):
            if self.zpmode:
                return
            self.emit(lab if label is None else label, op, operand, c)

        if word == "ORG":
            v = self.ev.const(rest)
            if self.zpmode and v >= 0x400:
                self.zpmode = False
                self.out.code.append(f"* ORG {fmt(v)} (ROMLOC): the image places this module")
            self.loc = v
            return
        if word == "BLOCK":
            n = self.ev.const(rest)
            if self.zpmode:
                self.loc += n
            else:
                E("DS", fmt(n))
            return
        if word == "REPEAT":
            m = re.match(r"(.*?),\s*<\s*(.*?)\s*>?\s*$", rest)
            if not m:
                raise PortError("REPEAT form")
            count = self.ev.const(m.group(1))
            body = m.group(2).strip()
            for k in range(count):
                if lab and k == 0 and not self.zpmode:
                    self.emit(lab, "", "", "")      # op() folds it into the first copy
                self.op(body, comment if k == 0 else "", [lab] if (lab and k == 0) else [])
            return
        m = _STR.match(s)
        if m:
            kind, txt = m.groups()
            data = [ord(c) for c in txt]
            if kind in ("DC", "DCI", "DCE"):
                data[-1] |= 0x80
                if kind == "DCI":
                    self.q += 1
                elif kind == "DCE":
                    self.q += 2
                self.ev.consts["Q"] = self.q
            self.data(data, comment, lab, f'"{txt}"')
            return
        if word == "ACRLF":
            self.data([13, 10], comment, lab)
            return
        if word in ("SKIP1", "SKIP2"):
            self.data([0x24 if word == "SKIP1" else 0x2C], comment or f"{word}: BIT opcode skips", lab)
            return
        if word == "XWD":
            a, b = rest.split(",")
            if self.ev.const(a) != 0o1000:
                raise PortError("XWD other than ^O1000,byte")
            self.data([self.ev.const(b)], comment, lab)
            return
        if word == "EXP":
            self.data([self.ev.const(x) for x in rest.split(",")], comment, lab)
            return
        if word == "ADR":
            arg = rest.strip()
            if arg.startswith("(") or arg.startswith("<"):
                arg = arg[1:-1]
            if self.zpmode:
                self.loc += 2
                return
            E("DA", self.ev.merlin(arg, fold=False))
            return
        if word in MACROS:
            for i, (op2, operand2) in enumerate(MACROS[word](self, rest)):
                if self.zpmode:
                    self.loc += self.size(op2, operand2) if op2 not in ("DB", "LABEL") else (1 if op2 == "DB" else 0)
                    continue
                if op2 == "LABEL":
                    self.emit(operand2, "", "", "")
                    continue
                self.emit(lab if i == 0 else "", op2, operand2, comment if i == 0 else "")
            return
        base, mode = split_mnemonic(word)
        if base is None:
            # a bare expression: one data byte
            self.data([self.ev.merlin(s)], comment, lab, raw=True)
            return
        if self.zpmode:
            self.loc += self.size(word, rest)
            return
        E(base, self.operand(base, mode, rest))

    def operand(self, base: str, mode: str, rest: str) -> str:
        rest = rest.strip()
        if rest.endswith(","):
            rest = rest[:-1].strip()
        if base in ACCUM and rest in ("A", ""):
            return ""
        if base in IMPLIED:
            return ""
        if mode == "I":
            return "#" + self.ev.merlin(rest)
        if mode == "DY":
            return "(" + self.ev.merlin(rest) + "),Y"
        if mode == "D":                      # JMPD: JMP (abs)
            return "(" + self.ev.merlin(rest) + ")"
        idx = ""
        m = re.match(r"^(.*?),\s*([XY])$", rest)
        if m:
            rest, idx = m.group(1), "," + m.group(2)
        return self.ev.merlin(rest, fold=base not in BRANCHES and base not in ("JMP", "JSR")) + idx

    def data(self, items, comment, lab, text=None, raw=False):
        if self.zpmode:
            self.loc += len(items)
            return
        vals = [it if raw else fmt(it) for it in items]
        for k in range(0, len(vals), 8):
            self.emit(lab if k == 0 else "", "DB", ",".join(vals[k:k + 8]),
                      (comment if k == 0 else "") or (text or "") if k == 0 else "")


def split_mnemonic(word: str):
    w = word.upper()
    if w in MNEMONICS:
        return w, ""
    if w == "JMPD":
        return "JMP", "D"
    for suf in ("DY", "I"):
        if w.endswith(suf) and w[:-len(suf)] in MNEMONICS:
            return w[:-len(suf)], suf
    return None, None


def _wd(t: Translator, rest: str):
    return rest.strip()


def _plus1(t: Translator, wd: str) -> str:
    return t.ev.merlin(f"<{wd}>+1")


def _lo(t, wd):
    node = t.ev.parse(wd)
    v = t.ev.value(node)
    if v is not None and not t.ev.symbolic(node):
        return "#" + fmt(v & 0xFF)
    return "#<" + t.ev.merlin(wd)


def _hi(t, wd):
    node = t.ev.parse(wd)
    v = t.ev.value(node)
    if v is not None and not t.ev.symbolic(node):
        return "#" + fmt((v >> 8) & 0xFF)
    return "#>" + t.ev.merlin(wd)


def _incw(t: Translator, r: str):
    t.uniq += 1
    lab = f"INCW{t.uniq}"
    return [("INC", t.ev.merlin(r)), ("BNE", lab), ("INC", _plus1(t, r)), ("LABEL", lab)]


def _jcc(branch):
    def f(t: Translator, wd: str):
        t.uniq += 1
        lab = f"JCC{t.uniq}"
        return [(branch, lab), ("JMP", t.ev.merlin(wd, fold=False)), ("LABEL", lab)]
    return f


MACROS = {
    "SYNCHK": lambda t, q: [("LDA", "#" + t.ev.merlin(q)), ("JSR", "SYNCHR")],
    "LDWD": lambda t, w: [("LDA", t.ev.merlin(w)), ("LDY", _plus1(t, w))],
    "LDWDI": lambda t, w: [("LDA", _lo(t, w)), ("LDY", _hi(t, w))],
    "LDWX": lambda t, w: [("LDA", t.ev.merlin(w)), ("LDX", _plus1(t, w))],
    "LDWXI": lambda t, w: [("LDA", _lo(t, w)), ("LDX", _hi(t, w))],
    "LDXY": lambda t, w: [("LDX", t.ev.merlin(w)), ("LDY", _plus1(t, w))],
    "LDXYI": lambda t, w: [("LDX", _lo(t, w)), ("LDY", _hi(t, w))],
    "STWD": lambda t, w: [("STA", t.ev.merlin(w)), ("STY", _plus1(t, w))],
    "STWX": lambda t, w: [("STA", t.ev.merlin(w)), ("STX", _plus1(t, w))],
    "STXY": lambda t, w: [("STX", t.ev.merlin(w)), ("STY", _plus1(t, w))],
    "CLR": lambda t, w: [("LDA", "#$00"), ("STA", t.ev.merlin(w))],
    "COM": lambda t, w: [("LDA", t.ev.merlin(w)), ("EOR", "#$FF"), ("STA", t.ev.merlin(w))],
    "PULWD": lambda t, w: [("PLA", ""), ("STA", t.ev.merlin(w)), ("PLA", ""), ("STA", _plus1(t, w))],
    "PSHWD": lambda t, w: [("LDA", _plus1(t, w)), ("PHA", ""), ("LDA", t.ev.merlin(w)), ("PHA", "")],
    "JEQ": _jcc("BNE"),
    "JNE": _jcc("BEQ"),
    "INCW": _incw,
}
for _b in BRANCHES:
    MACROS[_b + "A"] = (lambda br: (lambda t, q: [(br, t.ev.merlin(q, fold=False))]))(_b)


def prescan_multi(lines: list[str]) -> set[str]:
    """Symbols assigned more than once anywhere (any conditional branch)."""
    seen, multi = {}, set()
    for raw in lines:
        code, _ = split_comment(raw)
        for m in re.finditer(r"(?:^|[<\s])([A-Za-z$%][A-Za-z0-9$%.]*)\s*==?(?!=)", code):
            name = m.group(1)
            seen[name] = seen.get(name, 0) + 1
            if seen[name] > 1:
                multi.add(name)
    return multi


HEADER = """\
*==============================================================================
* {name} -- MECHANICAL TRANSLATION, generated by tools/msport.py.  Do not edit:
* src/basic/ is the maintained port; this file is what it was seeded from.
*
* Microsoft BASIC for 6502, version 1.1.  Copyright (c) Microsoft Corporation.
* MIT License: see third_party/BASIC-M6502/LICENSE.  Translated from
* third_party/BASIC-M6502/m6502.asm (MACRO-10) to Merlin32, conditionals
* resolved for the source's REALIO=4 (Apple) configuration, LNGERR=1.
*==============================================================================
"""


# Switches the source offers, set differently from its own defaults.
# LNGERR=1: the long error messages.  Their table's byte offsets are the
# error codes the Applesoft manual documents (p.81: 0 NEXT WITHOUT FOR,
# 16 SYNTAX, ... 224 UNDEF'D FUNCTION).
SWITCHES = {"LNGERR": 1}


def configure(lines: list[str]) -> list[str]:
    out, seen = [], set()
    for ln in lines:
        m = re.match(r"^(\w+)==\s*(\d+)(\s*;.*)?$", ln)
        if m and m.group(1) in SWITCHES and m.group(1) not in seen:
            seen.add(m.group(1))
            ln = f"{m.group(1)}=={SWITCHES[m.group(1)]}{m.group(3) or ''}"
        out.append(ln)
    if seen != set(SWITCHES):
        raise PortError(f"switches not found in the source: {sorted(set(SWITCHES) - seen)}")
    return out


def translate() -> Out:
    lines = configure(SRC.read_text(encoding="latin-1").splitlines())
    # Dry run: which names does the ACTIVE code assign more than once?
    # (ERRNF==Q appears in both the short and long error tables, but only one
    # is assembled: it is a constant, and must stay a name.)
    dry = Translator()
    dry.ev.multi = prescan_multi(lines)
    dry.run(lines)
    t = Translator()
    t.ev.multi = {n for n, k in dry.assigned.items() if k > 1} | {"Q"}
    t.run(lines)
    if t.pp.stack:
        raise PortError(f"unclosed conditionals at end of file: {t.pp.stack}")
    return t.out


# The maintained port's files, in the order that corresponds to the translation.
PARTS = {"zp.s": ["zp.s"], "basic.s": ["basic.s", "math.s"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--diff", action="store_true", help="diff the translation against src/basic/")
    a = ap.parse_args()
    try:
        out = translate()
    except PortError as e:
        print(f"msport: {e}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    files = {"zp.s": out.zp, "basic.s": out.code}
    for name, body in files.items():
        (OUT / name).write_text(HEADER.format(name=name) + "\n".join(body) + "\n")
    print(f"msport: wrote {OUT.relative_to(REPO)}/zp.s ({len(out.zp)} lines), basic.s ({len(out.code)} lines)")
    if a.diff:
        for name, parts in PARTS.items():
            mine = "".join((REPO / "src" / "basic" / p).read_text() for p in parts)
            sys.stdout.writelines(difflib.unified_diff(
                (OUT / name).read_text().splitlines(True), mine.splitlines(True),
                f"translation/{name}", "src/basic/" + "+".join(parts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
