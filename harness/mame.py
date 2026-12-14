"""MAME tier: run a scenario on the emulated enhanced IIe with a candidate ROM.

Isolation (spec 7, "MAME adapter"):
  - the candidate's halves go in a private rompath under the reference
    file names, AHEAD of the user's ROM directory, which supplies only the
    unchanged character, keyboard and card ROMs;
  - -noreadconfig and private cfg/nvram directories: no user mame.ini,
    no saved state, no stale configuration;
  - every slot is named explicitly by the scenario;
  - probe.lua reports FNV hashes of the loaded region and the runner REFUSES
    the run unless both candidate halves are found there.  MAME prints
    "WRONG CHECKSUMS" for a candidate: that is expected and not an error.

Locating MAME: $OPENII_MAME, else `mame` on PATH, else the Ample app.
Locating the ROM directory: $OPENII_MAME_ROMS, else Ample's support dir.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE / "lua" / "probe.lua"
# Runs are headless: -video none alone still lets SDL register MAME as a
# foreground app on macOS (Dock icon, keyboard focus taken from the terminal).
# The dummy drivers keep SDL off the window server; the hint covers SDL
# builds that reach it anyway.
HEADLESS_ENV = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy",
                "SDL_MAC_BACKGROUND_APP": "1"}
AMPLE_MAME = Path("/Applications/Ample.app/Contents/MacOS/mame64")
AMPLE_ROMS = Path.home() / "Library/Application Support/Ample/roms"

FRAME_CYCLES = 17030   # NTSC IIe: 65 cycles x 262 lines


def find_mame() -> str | None:
    env = os.environ.get("OPENII_MAME")
    if env:
        return env if Path(env).exists() else None
    for name in ("mame", "mame64"):
        p = shutil.which(name)
        if p:
            return p
    return str(AMPLE_MAME) if AMPLE_MAME.exists() else None


def find_roms() -> Path | None:
    env = os.environ.get("OPENII_MAME_ROMS")
    p = Path(env) if env else AMPLE_ROMS
    return p if p.is_dir() else None


def availability() -> tuple[bool, str]:
    mame = find_mame()
    if not mame:
        return False, "no MAME binary (set OPENII_MAME)"
    roms = find_roms()
    if not roms:
        return False, "no MAME ROM directory (set OPENII_MAME_ROMS)"
    if not any((roms / n).exists() for n in ("apple2e.zip", "apple2e", "apple2ee.zip", "apple2ee")):
        return False, f"{roms} has no apple2e ROM set (character/keyboard ROMs are needed)"
    return True, mame


def mame_version(mame: str) -> str:
    try:
        return subprocess.run([mame, "-version"], capture_output=True, text=True, timeout=30,
                              env=dict(os.environ, **HEADLESS_ENV)).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def fnv32(data: bytes) -> int:
    h = 0x811C9DC5
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def _lua_str(s: str) -> str:
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch in '"\\':
            out.append("\\" + ch)
        elif 32 <= o < 127:
            out.append(ch)
        else:
            out.append(f"\\{o:03d}")
    out.append('"')
    return "".join(out)


def _lua_plan(out_path: Path, steps: list[dict], max_frames: int) -> str:
    items = []
    for s in steps:
        fields = []
        for k, v in s.items():
            if isinstance(v, str):
                fields.append(f"{k}={_lua_str(v)}")
            else:
                fields.append(f"{k}={int(v)}")
        items.append("{" + ",".join(fields) + "}")
    return (f"return {{ out={_lua_str(str(out_path))}, max_frames={max_frames},\n"
            f"  steps={{ {', '.join(items)} }} }}\n")


@dataclass
class MameRun:
    status: str                          # DONE / TIMEOUT / ERROR / HARNESS_ERROR
    snapshots: dict[str, list[bytes]] = field(default_factory=dict)
    # 80-column rows per snapshot (aux/main interleaved); empty if the probe
    # found no auxiliary RAM (noaux).
    snapshots80: dict[str, list[bytes]] = field(default_factory=dict)
    noaux: bool = False
    peeks: dict[str, bytes] = field(default_factory=dict)
    # display switches per snapshot: text, mixed, page2, hires, altchar, col80
    modes: dict[str, dict[str, bool]] = field(default_factory=dict)
    # record_entries: transfers from RAM into the candidate ROM, as
    # {"target", "caller", "kind" (call/jump/return/brk/other), "n", "frame"}
    entries: list[dict] = field(default_factory=list)
    entries_full: bool = False
    # record_rom_reads: data reads of the candidate ROM by code in RAM, as
    # {"pc" (the reading instruction), "addr", "n", "frame"}; addresses only
    rom_reads: list[dict] = field(default_factory=list)
    rom_reads_full: bool = False
    # record_screen_writes: writes to $0400-$07FF as {"pc" (the CPU's, within
    # the writing instruction), "data" (the value written), "n", "frame",
    # "addr" (the first one's)}
    screen_writes: list[dict] = field(default_factory=list)
    screen_writes_full: bool = False
    region_hashes: list[int] = field(default_factory=list)
    frame: int = 0
    pc: int = 0
    detail: str = ""
    wall_s: float = 0.0
    log_tail: str = ""


MEDIA_SLOTS = {"flop1", "flop2"}


def stage_media(media: dict[str, Path], work: Path) -> tuple[list[str], dict[str, str]]:
    """Copy each image into the run's private directory: MAME mounts the copy,
    never the original (spec: disposable overlays, never write originals).
    Returns the MAME arguments and each original's sha256, for the post-run
    check that it is unchanged."""
    args, digests = [], {}
    (work / "media").mkdir(exist_ok=True)
    for slot, src in sorted(media.items()):
        if slot not in MEDIA_SLOTS:
            raise ValueError(f"unknown media slot {slot!r}")
        src = Path(src)
        data = src.read_bytes()
        digests[str(src)] = hashlib.sha256(data).hexdigest()
        copy = work / "media" / f"{slot}{src.suffix.lower()}"
        copy.write_bytes(data)
        args += [f"-{slot}", str(copy)]
    return args, digests


def originals_unchanged(digests: dict[str, str]) -> list[str]:
    return [p for p, d in digests.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest() != d]


def run(scenario: dict, rom: bytes, target: dict, mame: str, roms: Path,
        wall_timeout_s: float = 120.0, keep: Path | None = None,
        expect_rom: bytes | None = None, media: dict[str, Path] | None = None) -> MameRun:
    """expect_rom exists for the harness self-test: hand it a different image
    and the identity check must refuse the run.  media: {"flop1": image path}."""
    ref = target["reference"]
    work = Path(tempfile.mkdtemp(prefix="openii-mame-"))
    try:
        machine_dir = work / "roms" / ref["mame_machine"]
        machine_dir.mkdir(parents=True)
        (machine_dir / ref["cd"]["mame_name"]).write_bytes(rom[:0x2000])
        (machine_dir / ref["ef"]["mame_name"]).write_bytes(rom[0x2000:])
        for d in ("cfg", "nvram", "diff", "snap"):
            (work / d).mkdir()
        out = work / "result.txt"
        steps = [_mame_step(s) for s in scenario["steps"]]
        (work / "plan.lua").write_text(_lua_plan(out, steps, scenario.get("max_frames", 1200)))
        args = [mame, ref["mame_machine"], "-noreadconfig",
                "-rompath", f"{work / 'roms'};{roms}",
                "-cfg_directory", str(work / "cfg"), "-nvram_directory", str(work / "nvram"),
                "-diff_directory", str(work / "diff"), "-snapshot_directory", str(work / "snap"),
                "-video", "none", "-sound", "none", "-nothrottle", "-skip_gameinfo",
                "-nomouse", "-autoboot_script", str(PROBE)]
        args += scenario.get("mame_args", [])
        media_args, digests = stage_media(media or {}, work)
        args += media_args
        env = dict(os.environ, OPENII_PLAN=str(work / "plan.lua"), **HEADLESS_ENV)
        t0 = time.time()
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=wall_timeout_s, env=env)
            log = proc.stdout + proc.stderr
        except subprocess.TimeoutExpired as e:
            return MameRun("HARNESS_ERROR", detail=f"wall-clock watchdog: {wall_timeout_s}s",
                           log_tail=str(e.stdout or "")[-2000:], wall_s=time.time() - t0)
        wall = time.time() - t0
        if not out.exists():
            return MameRun("HARNESS_ERROR", detail=f"MAME exited {proc.returncode} with no result",
                           log_tail=log[-2000:], wall_s=wall)
        changed = originals_unchanged(digests)
        if changed:
            return MameRun("HARNESS_ERROR", detail=f"an original disk image changed: {changed}", wall_s=wall)
        r = _parse(out.read_text(), log, wall)
        if r.status == "ERROR" and not r.region_hashes:
            tail = [ln for ln in log.splitlines()
                    if not any(k in ln for k in ("CHECKSUM", "EXPECTED:", "FOUND:", "might not run", "-video none"))]
            return MameRun("HARNESS_ERROR",
                           detail=f"probe wrote no status (MAME exit {proc.returncode}): "
                                  + " | ".join(tail[-6:]),
                           log_tail=log[-2000:], wall_s=wall)
        ident = expect_rom if expect_rom is not None else rom
        want = {fnv32(ident[:0x2000]), fnv32(ident[0x2000:])}
        if not want <= set(r.region_hashes):
            return MameRun("HARNESS_ERROR",
                           detail="the loaded ROM region does not contain the candidate: refusing the run",
                           log_tail=log[-2000:], wall_s=wall)
        return r
    finally:
        if keep is not None:
            shutil.copytree(work, keep, dirs_exist_ok=True)
        shutil.rmtree(work, ignore_errors=True)


def _mame_step(s: dict) -> dict:
    op = s["op"]
    if op == "type":
        return {"op": "type", "text": s["text"]}
    if op == "wait_text":
        return {"op": "wait_text", "text": s["text"], "timeout": s.get("timeout_frames", 600)}
    if op == "wait_frames":
        return {"op": "wait_frames", "n": s["n"]}
    if op == "snapshot":
        return {"op": "snapshot", "label": s["label"]}
    if op == "record_entries":
        if "call_via" in s:     # BASIC's CALL jump (CALLJ): a candidate ROM address
            via = int(str(s["call_via"]), 16)
            if not 0xC100 <= via <= 0xFFFF:
                raise ValueError(f"call_via ${via:04X}: a ROM address")
            return {"op": "record_entries", "call_via": via}
        return {"op": "record_entries"}
    if op == "record_rom_reads":
        return {"op": "record_rom_reads"}
    if op == "record_screen_writes":
        return {"op": "record_screen_writes"}
    if op == "peek":
        addr, n = int(str(s["addr"]), 16), int(s.get("len", 1))
        if addr < 0 or n < 1 or addr + n > 0xC000:
            raise ValueError(f"peek ${addr:04X}+{n}: RAM below $C000 only (no ROM byte leaves the emulator)")
        return {"op": "peek", "label": s["label"], "addr": addr, "len": n}
    raise ValueError(f"unknown step op {op!r}")


def _parse(text: str, log: str, wall: float) -> MameRun:
    r = MameRun("ERROR", wall_s=wall, log_tail=log[-2000:])
    current = None
    for ln in text.splitlines():
        parts = ln.split(" ", 2)
        tag = parts[0]
        if tag == "SNAP":
            current = parts[1]
            r.snapshots[current] = []
        elif tag == "ROW" and current is not None:
            r.snapshots[current].append(bytes.fromhex(parts[1]))
        elif tag == "ROW80" and current is not None:
            r.snapshots80.setdefault(current, []).append(bytes.fromhex(parts[1]))
        elif tag == "MODE" and current is not None:
            bits = [int(x, 16) & 0x80 != 0 for x in ln.split()[1:7]]
            r.modes[current] = dict(zip(("text", "mixed", "page2", "hires", "altchar", "col80"), bits))
        elif tag == "NOAUX":
            r.noaux = True
        elif tag == "ENTRY":
            t, c, kind, n, fr = ln.split()[1:]
            r.entries.append({"target": int(t, 16), "caller": int(c, 16), "kind": kind,
                              "n": int(n), "frame": int(fr)})
        elif tag == "ROMREAD":
            pc, addr, n, fr = ln.split()[1:]
            r.rom_reads.append({"pc": int(pc, 16), "addr": int(addr, 16), "n": int(n), "frame": int(fr)})
        elif tag == "ROMREADS_FULL":
            r.rom_reads_full = True
        elif tag == "SCRWRITE":
            pc, data, n, fr, addr = ln.split()[1:]
            r.screen_writes.append({"pc": int(pc, 16), "data": int(data, 16), "n": int(n),
                                    "frame": int(fr), "addr": int(addr, 16)})
        elif tag == "SCRWRITES_FULL":
            r.screen_writes_full = True
        elif tag == "ENTRIES_FULL":
            r.entries_full = True
        elif tag == "PEEK":
            r.peeks[parts[1]] = bytes.fromhex(parts[2])
        elif tag == "REGION":
            r.region_hashes.append(int(parts[2], 16))
        elif tag == "FRAME":
            r.frame = int(parts[1])
        elif tag == "PC":
            r.pc = int(parts[1], 16)
        elif tag == "STATUS":
            r.status = parts[1]
        elif tag in ("TIMEOUT", "BADSTEP"):
            r.detail = ln
    return r
