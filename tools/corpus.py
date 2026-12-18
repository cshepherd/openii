#!/usr/bin/env python3
"""corpus.py -- the local disk-image corpus (spec section 9): manifest and runner.

  python3 tools/corpus.py scan DIR [DIR ...]     write build/corpus/manifest.json
  python3 tools/corpus.py list                   what the manifest holds
  python3 tools/corpus.py run [--seconds 15] [--only SHA_PREFIX ...]
                                [--jobs N] [--resume] [--held-out]
                                [--entries] [--rom-reads] [--failed]

--entries records every transfer of control from RAM into the candidate ROM
(harness record_entries), and every ROM address a BASIC program CALLs, and
ranks the addresses that are not documented entries, by distinct titles:
the lab's questions.
--rom-reads records the candidate ROM addresses that code in RAM reads as
data (harness record_rom_reads: addresses and counts, never bytes).
--failed reruns only images whose last result with this ROM was not a
screen of their own (or was a BASIC error message).

Held-out partition (spec section 9): one title in five, chosen by a hash of
its normalised title (so a title's disks and versions stay together), is
held out.  `run` skips it unless --held-out, which runs it alone: look at
those results only to validate, never to choose what to fix.  A held-out
title whose failure was looked into all the same is no longer unseen: it is
named in SEEN, with the date and the reason, and runs with the development
partition from then on.

Images stay where they are: the manifest records paths and SHA-256 and lives
under build/ (ignored by git), because the corpus is the user's own and is not
redistributed.  Every run mounts a private copy (harness/mame.py stage_media)
and checks afterwards that the original did not change.

Reference runs are the lab's job, not this workspace's.  So a run here
classifies only what the CANDIDATE did, and the corpus verdict stays NOT_RUN
on the reference side: denominator 0, no PASS.  What a candidate run is good
for is finding work: results are grouped by the first unsupported ROM entry
reached, ranked by the number of distinct titles that reach it.

Candidate outcomes:
  TRAP <ENTRY>    the firmware reported an unimplemented entry (spec 6.E)
  BREAK           the default BRK display appeared (a BRK outside ROM)
  MONITOR         the Monitor prompt, with neither of the above, on a text screen
  RUNNING         the screen is the disk's, not the firmware's
  NO_BOOT         the firmware's banner and nothing else, on a text screen
                  (a graphics mode hides the text page: RUNNING, with the mode)
  HARNESS_ERROR   the run itself failed

Exit: 0 ran (informational), 1 harness errors, 2 NOT_RUN (no manifest, no
MAME, or nothing runnable).
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
import threading
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import mame  # noqa: E402
from harness.iie import decode_char  # noqa: E402

MANIFEST = REPO / "build" / "corpus" / "manifest.json"
JOURNAL = REPO / "build" / "results" / "corpus.jsonl"
ROM = REPO / "dist" / "openii-iie-enhanced.rom"
SYMS = REPO / "dist" / "openii.sym.json"
TARGET = REPO / "targets" / "iie-enhanced.json"

EXTS = {".dsk", ".do", ".po", ".woz", ".nib", ".2mg"}
SHRINKIT = {".sdk", ".shk", ".bxy"}      # NuFX: no reader in the standard library; counted, not read
METADATA_DIRS = {".AppleDouble", "__MACOSX"}   # Mac file servers' attribute sidecars: no disk data
MAX_IMAGE = 64 << 20                     # larger than any floppy or small hard disk image: not read
SIZE_525 = 143360
SIZE_NIB = 35 * 6656    # a .nib image: 35 tracks of 6656 nibbles (MAME loads no other size)
# The machine for every run: Disk II (16-sector) in slot 6, nothing else.
MAME_ARGS = ["-sl1", "", "-sl2", "", "-sl3", "", "-sl4", "", "-sl5", "",
             "-sl6", "diskiing", "-sl7", "", "-aux", "ext80"]

# ProDOS block n of a DOS-ordered 140K image = two DOS logical sectors.
_BLOCK_SECTORS = {0: (0x0, 0xE), 1: (0xD, 0xC), 2: (0xB, 0xA), 3: (0x9, 0x8),
                  4: (0x7, 0x6), 5: (0x5, 0x4), 6: (0x3, 0x2), 7: (0x1, 0xF)}


# ------------------------------------------------------------------- scan
def _block(data: bytes, n: int, dos_order: bool) -> bytes:
    if not dos_order:
        return data[n * 512:(n + 1) * 512]
    track, i = divmod(n, 8)
    a, b = _BLOCK_SECTORS[i]
    return (data[(track * 16 + a) * 256:(track * 16 + a + 1) * 256]
            + data[(track * 16 + b) * 256:(track * 16 + b + 1) * 256])


def _prodos(data: bytes, dos_order: bool) -> dict | None:
    """The volume directory, if block 2 holds a valid ProDOS volume header."""
    try:
        hdr = _block(data, 2, dos_order)
    except IndexError:
        return None
    # storage type $F, no previous block, entry length $27, 13 entries a block
    if len(hdr) < 512 or hdr[4] >> 4 != 0xF or hdr[0] | hdr[1] or hdr[0x23] != 0x27 or hdr[0x24] != 0x0D:
        return None
    vol = hdr[5:5 + (hdr[4] & 0x0F)].decode("latin-1")
    names, n, seen = [], 2, set()
    while n and n not in seen and len(seen) < 64:
        seen.add(n)
        d = _block(data, n, dos_order)
        if len(d) < 512:
            break
        for e in range(13):
            o = 4 + e * 0x27
            st = d[o]
            if st and st >> 4 not in (0xE, 0xF):
                names.append((d[o + 1:o + 1 + (st & 0x0F)].decode("latin-1"), d[o + 0x10]))
        n = d[2] | d[3] << 8
    return {"volume": vol, "files": names}


def _dos33(data: bytes) -> bool:
    vtoc = data[(17 * 16) * 256:(17 * 16 + 1) * 256]
    return len(vtoc) == 256 and vtoc[1] == 17 and vtoc[0x27] == 122 and vtoc[0x34] == 35 and vtoc[0x35] == 16


def classify(path: Path, data: bytes) -> dict:
    ext = path.suffix.lower()
    info = {"container": ext.lstrip("."), "size": len(data), "media": "unknown",
            "fs": "unknown", "volume": None, "bootable": None, "runnable": False, "why": ""}
    payload, order_dos = data, ext in (".dsk", ".do")
    if ext == ".2mg" and data[:4] == b"2IMG":
        fmt = int.from_bytes(data[0x0C:0x10], "little")
        off, ln = int.from_bytes(data[0x18:0x1C], "little"), int.from_bytes(data[0x1C:0x20], "little")
        payload, order_dos = data[off:off + ln], fmt == 0
    if ext == ".woz":
        info.update(media="5.25" if data[:4] == b"WOZ2" or data[:4] == b"WOZ1" else "unknown")
        info.update(runnable=info["media"] == "5.25", why="WOZ: filesystem not inspected")
        return info
    if ext == ".nib":
        if len(data) != SIZE_NIB:
            info.update(why=f"nibble image of {len(data)} bytes, not 35 tracks of 6656")
            return info
        info.update(media="5.25", runnable=True, why="nibble image: filesystem not inspected")
        return info
    size = len(payload)
    info["media"] = {SIZE_525: "5.25", 819200: "3.5"}.get(size, "hdd" if size > 819200 else "unknown")
    if size == SIZE_525 and order_dos and _dos33(payload):
        info.update(fs="dos33", bootable=payload[0] == 0x01)
    pro, misordered = _prodos(payload, order_dos), False
    if pro is None and size == SIZE_525:
        pro, misordered = _prodos(payload, not order_dos), True
        pro = pro if pro else None
    if pro and info["fs"] == "unknown":
        files = {n.upper(): t for n, t in pro["files"]}
        info.update(fs="prodos", volume="/" + pro["volume"],
                    bootable=files.get("PRODOS") == 0xFF)
        if misordered:
            info["why"] = "sector order does not match the file extension"
    info["runnable"] = info["media"] == "5.25" and ext in (".dsk", ".do", ".po") and not info["why"]
    if info["media"] != "5.25":
        info["why"] = info["why"] or f"{info['media']} media: needs a controller other than Disk II"
    elif info["bootable"] is False:
        info["why"] = "no boot code a Disk II boot can reach (data disk)"
    return info


def found(dirs: list[Path], skipped: dict[str, int]):
    """(where, inner name, packing, bytes) for every disk image under dirs:
    plain, gzip-compressed (NAME.dsk.gz) or a member of a zip.  Only disk
    image names are opened; nothing else in an archive is read.  A NAME.dsk.gz
    is what its first bytes say: gzip, a zip, or the image itself."""
    for d in dirs:
        for p in sorted(Path(d).expanduser().rglob("*")):
            if not p.is_file() or ".app/" in str(p) or p.name.startswith("._") \
                    or METADATA_DIRS & set(p.parts):
                continue
            suf = p.suffix.lower()
            try:
                if suf in EXTS:
                    yield str(p), p.name, None, p.read_bytes()
                elif suf == ".gz" and Path(p.stem).suffix.lower() in EXTS:
                    with p.open("rb") as f:
                        magic = f.read(2)
                    if magic == b"PK":
                        suf = ".zip"            # a zip under a .gz name: read below
                    elif magic != b"\x1f\x8b":
                        yield str(p), p.stem, "renamed", p.read_bytes()
                        continue
                    else:
                        with gzip.open(p) as f:
                            data = f.read(MAX_IMAGE + 1)
                        if len(data) > MAX_IMAGE:
                            skipped["too large"] = skipped.get("too large", 0) + 1
                            continue
                        yield str(p), p.stem, "gz", data
                        continue
                if suf == ".zip":
                    with zipfile.ZipFile(p) as z:
                        for m in z.infolist():
                            name = Path(m.filename).name
                            if m.is_dir() or name.startswith("._") or Path(name).suffix.lower() not in EXTS:
                                continue
                            if m.file_size > MAX_IMAGE:
                                skipped["too large"] = skipped.get("too large", 0) + 1
                                continue
                            yield str(p), m.filename, "zip", z.read(m)
                if suf in SHRINKIT:
                    skipped["ShrinkIt archive (not read)"] = skipped.get("ShrinkIt archive (not read)", 0) + 1
            except (OSError, EOFError, zipfile.BadZipFile, NotImplementedError, RuntimeError):
                skipped["unreadable archive"] = skipped.get("unreadable archive", 0) + 1


def image_bytes(img: dict) -> bytes:
    """An image's bytes, unpacked if it is in an archive (the archive is only read)."""
    if img.get("packed") == "gz":
        with gzip.open(img["path"]) as f:
            return f.read()
    if img.get("packed") == "zip":
        with zipfile.ZipFile(img["path"]) as z:
            return z.read(img["member"])
    return Path(img["path"]).read_bytes()      # plain, or "renamed": an image under a .gz name


def scan(dirs: list[Path]) -> dict:
    images: dict[str, dict] = {}
    skipped: dict[str, int] = {}
    for where, inner, packed, data in found(dirs, skipped):
        sha = hashlib.sha256(data).hexdigest()
        label = where if packed != "zip" else f"{where}!{inner}"
        if sha in images:
            images[sha]["duplicates"].append(label)
            continue
        title = Path(Path(inner).name).stem
        images[sha] = {"sha256": sha, "path": where, "packed": packed,
                       "member": inner if packed == "zip" else None, "title": title, "duplicates": [],
                       "partition": partition(title),
                       **classify(Path(inner), data),
                       "expected_machine": "iie-enhanced-128k", "input_script": None,
                       "timeout_s": 15, "reference_status": "NOT_RUN"}
    titles = {i["title"].lower() for i in images.values()}
    return {"_doc": "local corpus manifest: user's own images, never redistributed. "
                    "reference_status is the lab's to fill.",
            "scanned": [str(Path(d).expanduser()) for d in dirs],
            "counts": {"images": len(images), "unique_titles": len(titles),
                       "runnable": sum(1 for i in images.values() if i["runnable"]),
                       "runnable_held_out": sum(1 for i in images.values()
                                                if i["runnable"] and i["partition"] == "held_out"),
                       "duplicate_files": sum(len(i["duplicates"]) for i in images.values()),
                       "packed": sum(1 for i in images.values() if i["packed"]),
                       "skipped": skipped},
            "images": sorted(images.values(), key=lambda i: i["path"])}


HELD_OUT_MOD = 5


def title_key(title: str) -> str:
    """A title without case, punctuation or disk/side markers, so that a
    title's disks group together: "Zork I (Side A)" and "zork_i" agree."""
    t = re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", title.lower())
    t = re.sub(r"\b(side|disk|disc)\s*[0-9a-d]\b", " ", t)
    return re.sub(r"[^a-z0-9]+", "", t)


# Held-out titles (by title_key) that were looked into, so no longer unseen.
# Each was a failure the held-out partition found: count it as one when the
# partition's results are reported, then leave it out of them.
SEEN = {
    "healthtest": "2026-12-14: the lab's write-up of why it fails (it jumps to $DF83) was handed to I; "
                  "the owner moved it to dev (docs/learning-log.md)",
    "bestofmuse": "2026-12-14: the lab's report of 2026-12-13 says it tests the ROM byte at $E005; "
                  "the owner moved it to dev so that the question can be asked (basic.corpus.023)",
    "microbarmate1": "2026-12-14: the lab's table of causes says a LIST in its program ends it on OpenII; "
                     "the owner moved it to dev (basic.corpus.025)",
    "warezlister": "2026-12-14: the lab's table of causes says it runs TEXT with 80 columns on; "
                   "the owner moved it to dev (text80.window.001)",
    "carmenworld2": "2026-12-15: the lab's report of failures by cause (2026-12-14) says the carry "
                    "$FB2F returns differs; the owner moved it to dev (contract monitor.carry.001)",
    "softporn": "2026-12-15: the lab's report of failures by cause (2026-12-14) says it enters four "
                "unlisted BASIC addresses; the owner moved it to dev (contract basic.corpus.030)",
    "thecorrespondent": "2026-12-15: the lab's report on it and Word Attack! (2026-12-15) says it enters "
                        "$E74F and seven more unlisted ROM addresses; the owner moved it to dev "
                        "(contract basic.corpus.032)",
}


def held_out_by_hash(title: str) -> bool:
    h = hashlib.sha256(title_key(title).encode()).hexdigest()
    return int(h[:8], 16) % HELD_OUT_MOD == 0


def partition(title: str) -> str:
    return "held_out" if held_out_by_hash(title) and title_key(title) not in SEEN else "dev"


def load_manifest(path: Path) -> dict:
    """The manifest, with each image's partition as the rule stands now: the
    one a scan recorded may be older than SEEN."""
    man = json.loads(path.read_text())
    for i in man["images"]:
        i["partition"] = partition(i["title"])
    return man


def select(man: dict, only: list[str], held_out: bool) -> list[dict]:
    """Runnable images of the partition asked for (--only narrows further)."""
    want = "held_out" if held_out else "dev"
    return [i for i in man["images"] if i["runnable"]
            and i.get("partition", partition(i["title"])) == want
            and (not only or any(i["sha256"].startswith(p) for p in only))]


def done_before(journal: Path, rom_sha: str, seconds: int, entries: bool = False) -> set[str]:
    """Images the journal already has a result for, with this ROM and length
    (and, for --entries, with entries recorded)."""
    out = set()
    if journal.exists():
        for ln in journal.read_text().splitlines():
            try:
                j = json.loads(ln)
            except ValueError:
                continue
            if j.get("rom_sha256") == rom_sha and j.get("seconds") == seconds \
                    and j.get("outcome") != "HARNESS_ERROR" and (not entries or "entries" in j):
                out.add(j["sha256"])
    return out


# -------------------------------------------------------------------- run
TRAP_RE = re.compile(r"OPENII: UNSUPPORTED ROM ENTRY \$([0-9A-F]{4})")
# Four blanks after the dash, as the reference prints it (monitor.brkdef.entry.001
# answer 3); two on builds before 2785d5d, whose results the journal still holds.
BREAK_RE = re.compile(r"^[0-9A-F]{4}-(?:  |    )A=[0-9A-F]{2} X=")


def mode_name(m: dict | None) -> str:
    """The display switches as words: 'text page 1', 'hi-res page 2, mixed'."""
    if not m:
        return ""
    page = "page 2" if m["page2"] and not m["col80"] else "page 1"
    if m["text"]:
        return "text, 80 columns" if m["col80"] else f"text {page}"
    return f"{'hi-res' if m['hires'] else 'lo-res'} {page}" + (", mixed" if m["mixed"] else "")


# OpenII's power-on banner prefixes: "OPENII ROM" (1.0, and before b03d555) and
# "OPENII COMPUTER" (b03d555 only); journals may hold either.
BANNERS = ("OPENII COMPUTER", "OPENII ROM")

def outcome(lines: list[str], entry_names: dict[int, str], mode: dict | None = None) -> tuple[str, str]:
    """Classify a candidate screen.  Order matters: the firmware's own reports
    win over anything else on the screen, even one a graphics mode hides."""
    text = "\n".join(lines)
    m = TRAP_RE.search(text)
    if m:
        addr = int(m.group(1), 16)
        return "TRAP", entry_names.get(addr, f"${addr:04X}")
    for ln in lines:
        if BREAK_RE.match(ln):
            return "BREAK", ln[:4]
    body = [ln.rstrip() for ln in lines if ln.strip()]
    if mode and not mode["text"]:
        # Full-screen graphics hide the text page; a mixed screen shows rows
        # 20-23.  A banner or a '*' left on a hidden text page is neither a
        # failed boot nor the Monitor.
        shown = [ln.rstrip() for ln in lines[20:24] if ln.strip()] if mode["mixed"] else []
        return "RUNNING", shown[0][:40] if shown else f"({mode_name(mode)})"
    if "*" in body:
        return "MONITOR", ""
    if body and all(ln.lstrip().startswith(BANNERS) for ln in body):   # centred
        return "NO_BOOT", ""
    return "RUNNING", body[0][:40] if body else "(blank text page)"


def failed_before(journal: Path, rom_sha: str, seconds: int) -> set[str]:
    """Images whose latest result with this ROM and length was a firmware
    report, a banner-only boot, the Monitor, or a BASIC error message."""
    last: dict[str, dict] = {}
    if journal.exists():
        for ln in journal.read_text().splitlines():
            try:
                j = json.loads(ln)
            except ValueError:
                continue
            if j.get("rom_sha256") == rom_sha and j.get("seconds") == seconds:
                last[j["sha256"]] = j
    return {s for s, j in last.items()
            if j["outcome"] in ("TRAP", "BREAK", "NO_BOOT", "MONITOR", "HARNESS_ERROR")
            or (j["outcome"] == "RUNNING" and j["where"].strip().startswith("?"))}


def where_in(addr: int, syms: dict[str, int]) -> str:
    """The candidate's own label at or before addr ("LABEL+n")."""
    best = max(((v, k) for k, v in syms.items() if v <= addr and not k.startswith("PACK_")), default=None)
    if best is None:
        return "?"
    v, k = best
    return k if v == addr else f"{k}+{addr - v}"


# BASIC's function dispatch: a JMP in zero page (JMPER, src/basic/zp.s) to the
# function's routine, the reference's to its own.  Those are where each ROM
# keeps its functions, not addresses a program chose.
JMPER = 0x0090


def entry_report(results: list[dict], documented: dict[int, str], syms: dict[str, int]) -> list[str]:
    """ROM addresses that RAM code called or jumped to, or that a BASIC
    program CALLed (kind "basic"), not documented entries, ranked by
    distinct titles.  Left out: returns into ROM, BRKs (they enter through
    the vector: the BREAK outcome shows them), and BASIC's own function
    dispatch (a jump from JMPER)."""
    by: dict[int, dict] = {}
    for r in results:
        for e in r.get("entries", []):
            if e["kind"] in ("return", "brk") or e["target"] in documented:
                continue
            if e["kind"] == "jump" and e["caller"] == JMPER:
                continue
            b = by.setdefault(e["target"], {"titles": set(), "kinds": set()})
            b["titles"].add(r["title"].lower())
            b["kinds"].add(e["kind"])
    out = ["corpus: undocumented ROM addresses entered from RAM or by CALL, ranked by distinct titles"]
    for t, b in sorted(by.items(), key=lambda kv: (-len(kv[1]["titles"]), kv[0])):
        out.append(f"  {len(b['titles']):3d} title(s)  ${t:04X}  {'/'.join(sorted(b['kinds'])):<10} "
                   f"(OpenII: {where_in(t, syms)})  {', '.join(sorted(b['titles']))[:60]}")
    if not by:
        out.append("  none")
    return out


def snapshot_times(seconds: int) -> list[int]:
    """When a run of that length is looked at: 5, 15 and 60 s as far as they
    fall inside it, and always its end.  (The end was once left out, so
    that --seconds 30 stopped at 15.)"""
    return sorted({s for s in (5, 15, 60) if s < seconds} | {seconds})


def run_image(img: dict, rom: bytes, target: dict, seconds: int, entry_names: dict[int, str],
              entries: bool = False, rom_reads: bool = False, call_via: int | None = None) -> dict:
    """call_via: this build's CALLJ, BASIC's jump to a CALL's address, so that
    --entries also records the ROM addresses BASIC programs CALL."""
    marks = snapshot_times(seconds)
    rec = {"op": "record_entries"}
    if call_via is not None:
        rec["call_via"] = f"{call_via:04X}"
    steps = ([rec] if entries else []) + ([{"op": "record_rom_reads"}] if rom_reads else [])
    last = 0
    for s in marks:
        steps += [{"op": "wait_frames", "n": (s - last) * 60}, {"op": "snapshot", "label": f"t{s}"}]
        last = s
    scn = {"mame_args": MAME_ARGS, "max_frames": seconds * 60 + 120, "steps": steps}
    wall = (60 + seconds * 4) * (4 if entries or rom_reads else 1)
    with tempfile.TemporaryDirectory(prefix="openii-corpus-") as tmp:
        src = Path(img["path"])
        if img.get("packed"):    # unpacked into a private file; stage_media copies that in turn
            inner = img["member"] if img["packed"] == "zip" else src.stem
            src = Path(tmp) / ("image" + Path(inner).suffix.lower())
            src.write_bytes(image_bytes(img))
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(),
                     media={"flop1": src}, wall_timeout_s=wall)
    res = {"sha256": img["sha256"], "title": img["title"], "status": r.status, "detail": r.detail,
           "pc": f"{r.pc:04X}", "wall_s": round(r.wall_s, 1), "milestones": {}}
    if r.status == "HARNESS_ERROR":
        res["outcome"], res["where"] = "HARNESS_ERROR", r.detail
        return res
    if entries:
        res["entries"] = r.entries
        res["entries_full"] = r.entries_full
    if rom_reads:
        res["rom_reads"] = r.rom_reads
        res["rom_reads_full"] = r.rom_reads_full
    for label, rows in r.snapshots.items():
        lines = ["".join(decode_char(c) for c in row) for row in rows]
        mode = r.modes.get(label)
        kind, where = outcome(lines, entry_names, mode)
        res["milestones"][label] = {"outcome": kind, "where": where, "mode": mode_name(mode),
                                    "screen_sha": hashlib.sha256(b"".join(rows)).hexdigest()[:16]}
    final = res["milestones"][f"t{marks[-1]}"] if res["milestones"] else {"outcome": "HARNESS_ERROR", "where": "no snapshot"}
    # The first firmware report wins: a trap at 5 s is the first divergence even if the screen moved on.
    first = next((m for m in res["milestones"].values() if m["outcome"] in ("TRAP", "BREAK")), final)
    res["outcome"], res["where"] = first["outcome"], first["where"]
    return res


REFERENCE = REPO / "tests" / "corpus" / "reference.json"
FAILING = ("TRAP", "BREAK", "NO_BOOT", "MONITOR", "HARNESS_ERROR")


def failing(r: dict) -> bool:
    return r["outcome"] in FAILING or (r["outcome"] == "RUNNING" and r["where"].strip().startswith("?"))


def reference_outcomes() -> dict:
    """Image sha256 (first 16 hex digits) -> the lab's comparison, from
    reviewed contracts (tests/corpus/reference.json says which)."""
    return json.loads(REFERENCE.read_text())["images"] if REFERENCE.exists() else {}


def report(results: list[dict], ref: dict | None = None) -> list[str]:
    out = []
    clusters: dict[tuple[str, str], set[str]] = defaultdict(set)
    for r in results:
        clusters[(r["outcome"], r["where"])].add(r["title"].lower())
    out.append("corpus: candidate outcomes, clustered by first firmware report, ranked by distinct titles")
    for (kind, where), titles in sorted(clusters.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        out.append(f"  {len(titles):3d} title(s)  {kind:<13} {where:<20} {', '.join(sorted(titles))[:80]}")
    ref = reference_outcomes() if ref is None else ref
    bad = [r for r in results if failing(r)]
    verdict = [ref.get(r.get("sha256", "")[:16], {}).get("reference") for r in bad]
    out.append(f"corpus: reference passes not measured: denominator 0, no compatibility verdict")
    out.append(f"corpus: {len(results)} run(s), {len(bad)} failing: "
               f"{verdict.count('same')} fail the same way on the reference, "
               f"{verdict.count('further')} where the reference gets further, "
               f"{verdict.count('unloadable')} the reference cannot load either, "
               f"{sum(v not in ('same', 'further', 'unloadable') for v in verdict)} not compared "
               f"(reference outcomes: {REFERENCE.relative_to(REPO)})")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("dirs", nargs="+", type=Path)
    sub.add_parser("list")
    r = sub.add_parser("run")
    r.add_argument("--seconds", type=int, default=15)
    r.add_argument("--only", nargs="*", default=[])
    r.add_argument("--jobs", type=int, default=1, help="MAME runs at once (each has its own directories)")
    r.add_argument("--resume", action="store_true", help="skip images already run with this ROM and --seconds")
    r.add_argument("--held-out", action="store_true", help="run the held-out partition alone (validation)")
    r.add_argument("--entries", action="store_true", help="record transfers from RAM into the ROM (slower)")
    r.add_argument("--rom-reads", action="store_true", help="record ROM addresses read as data by code in RAM (slower)")
    r.add_argument("--failed", action="store_true", help="only images whose last result with this ROM failed")
    a = ap.parse_args()

    if a.cmd == "scan":
        man = scan(a.dirs)
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(man, indent=1) + "\n")
        c = man["counts"]
        print(f"corpus: {c['images']} unique images ({c['packed']} from gzip or zip; {c['duplicate_files']} "
              f"duplicate files), {c['unique_titles']} titles, {c['runnable']} runnable on Disk II "
              f"({c['runnable_held_out']} held out) -> {MANIFEST.relative_to(REPO)}")
        for why, n in sorted(c["skipped"].items()):
            print(f"corpus: not scanned: {n} {why}")
        return 0

    if not MANIFEST.exists():
        print("corpus: NOT_RUN -- no manifest; run: python3 tools/corpus.py scan DIR", file=sys.stderr)
        return 2
    man = load_manifest(MANIFEST)

    if a.cmd == "list":
        for i in man["images"]:
            flag = ("run " if i["runnable"] else "skip") + (" H" if i.get("partition") == "held_out" else "  ")
            print(f"{flag} {i['sha256'][:12]} {i['media']:>7} {i['fs']:<7} {str(i['volume'] or ''):<16} "
                  f"{i['title'][:36]:<36} {i['why']}")
        return 0

    ok, mame_path = mame.availability()
    if not ok:
        print(f"corpus: NOT_RUN -- MAME tier unavailable: {mame_path}", file=sys.stderr)
        return 2
    todo = select(man, a.only, a.held_out)
    if not todo:
        print("corpus: NOT_RUN -- nothing runnable selected", file=sys.stderr)
        return 2
    rom = ROM.read_bytes()
    target = json.loads(TARGET.read_text())
    syms = json.loads(SYMS.read_text())["symbols"]
    entries = json.loads((REPO / "abi/entries.json").read_text())["entries"]
    names = {int(e["addr"], 16): e["name"] for e in entries}
    names.update({int(v, 16): k for k, v in syms.items() if int(v, 16) not in names})
    rom_sha = hashlib.sha256(rom).hexdigest()
    version = mame.mame_version(mame_path)
    part = "held_out" if a.held_out else "dev"
    if a.failed:
        bad = failed_before(JOURNAL, rom_sha, a.seconds)
        todo = [i for i in todo if i["sha256"] in bad]
        print(f"corpus: {len(todo)} image(s) whose last result with this ROM failed")
    if a.resume:
        seen = done_before(JOURNAL, rom_sha, a.seconds, entries=a.entries)
        todo = [i for i in todo if i["sha256"] not in seen]
        print(f"corpus: resuming: {len(seen)} already run with this ROM, {len(todo)} to go")
    results = []
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    t0 = time.time()

    def one(img: dict) -> dict:
        res = run_image(img, rom, target, a.seconds, names, entries=a.entries, rom_reads=a.rom_reads,
                        call_via=int(syms["CALLJ"], 16))
        with lock:
            results.append(res)
            print(f"corpus: [{len(results)}/{len(todo)} {time.time() - t0:6.0f}s] {img['title'][:34]:<34} "
                  f"{res['outcome']:<13} {res['where']:<22} {res['wall_s']:5.1f}s", flush=True)
            with JOURNAL.open("a") as j:
                j.write(json.dumps({"t": time.time(), "rom_sha256": rom_sha, "mame": version,
                                    "seconds": a.seconds, "partition": part, **res}) + "\n")
        return res

    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        list(ex.map(one, todo))
    print(f"corpus: partition {part}, {len(results)} run(s) in {time.time() - t0:.0f}s with {a.jobs} job(s)")
    for ln in report(results):
        print(ln)
    if a.entries:
        sym_addrs = {k: int(v, 16) for k, v in syms.items()}
        for ln in entry_report(results, {int(e["addr"], 16): e["name"] for e in entries}, sym_addrs):
            print(ln)
    return 1 if any(r["outcome"] == "HARNESS_ERROR" for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
