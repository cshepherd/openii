#!/usr/bin/env python3
"""play.py -- an interactive MAME session on the latest build (make play).

  python3 tools/play.py [--disk IMAGE] [--disk2 IMAGE] [--check] [-- MAME ARGS...]

Runs dist/openii-iie-enhanced.rom as MAME's apple2ee in a window, with the
80-column card in the auxiliary slot.  The image is staged exactly as the
MAME tier stages it (harness/mame.py): the candidate's two halves first in
the ROM path, your ROM set after it for the character, keyboard and card
ROMs only.  harness/lua/guard.lua hashes the loaded region inside MAME and
exits if it is not the candidate.

--disk / --disk2 put a Disk II in slot 6 with a private copy of the image
in drive 1 / 2: writes go to the copy and are discarded, the original is
never touched (checked after the session).  With no disk, slot 6 is empty
and nothing boots.  Extra MAME options go after "--".

--check runs headless, verifies the candidate and exits (the self-test).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import mame  # noqa: E402

ROM = REPO / "dist" / "openii-iie-enhanced.rom"
TARGET = REPO / "targets" / "iie-enhanced.json"
GUARD = REPO / "harness" / "lua" / "guard.lua"


def session(rom: bytes, disks: dict[str, Path], extra: list[str], check: bool = False,
            expect_rom: bytes | None = None) -> tuple[int, str]:
    """Run MAME; return (exit code, guard verdict).  expect_rom exists for the
    self-test: hand it another image and the guard must refuse."""
    import json
    ok, why = mame.availability()
    if not ok:
        return 2, f"MAME tier unavailable: {why}"
    ref = json.loads(TARGET.read_text())["reference"]
    work = Path(tempfile.mkdtemp(prefix="openii-play-"))
    try:
        machine_dir = work / "roms" / ref["mame_machine"]
        machine_dir.mkdir(parents=True)
        (machine_dir / ref["cd"]["mame_name"]).write_bytes(rom[:0x2000])
        (machine_dir / ref["ef"]["mame_name"]).write_bytes(rom[0x2000:])
        for d in ("cfg", "nvram", "diff", "snap"):
            (work / d).mkdir()
        media_args, digests = mame.stage_media(disks, work)
        slot6 = ["-sl6", "diskiing"] if disks else ["-sl6", ""]
        args = [mame.find_mame(), ref["mame_machine"], "-noreadconfig",
                "-rompath", f"{work / 'roms'};{mame.find_roms()}",
                "-cfg_directory", str(work / "cfg"), "-nvram_directory", str(work / "nvram"),
                "-diff_directory", str(work / "diff"), "-snapshot_directory", str(work / "snap"),
                "-skip_gameinfo", "-autoboot_script", str(GUARD),
                "-sl1", "", "-sl2", "", "-sl3", "", "-sl4", "", "-sl5", "", "-sl7", "",
                *slot6, "-aux", "ext80", *media_args]
        ident = expect_rom if expect_rom is not None else rom
        env = dict(os.environ, OPENII_GUARD_OUT=str(work / "guard.txt"),
                   OPENII_EXPECT=",".join(f"{mame.fnv32(h):08X}" for h in (ident[:0x2000], ident[0x2000:])))
        if check:
            env.update(mame.HEADLESS_ENV, OPENII_CHECK_ONLY="1")
            args += ["-video", "none", "-sound", "none", "-nothrottle"]
        else:
            args += ["-window", "-nomaximize"]
        args += extra
        rc = subprocess.run(args, env=env, capture_output=check, timeout=120 if check else None).returncode
        verdict_file = work / "guard.txt"
        verdict = verdict_file.read_text().strip() if verdict_file.exists() else "NO VERDICT (the guard did not run)"
        changed = mame.originals_unchanged(digests)
        if changed:
            verdict += f"; an original disk image changed: {changed}"
        return rc, verdict
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--disk", type=Path, help="disk image for drive 1 (a private copy is mounted)")
    ap.add_argument("--disk2", type=Path, help="disk image for drive 2")
    ap.add_argument("--check", action="store_true", help="headless: verify the candidate loads, then exit")
    a = ap.parse_args(argv)
    if not ROM.exists():
        print("play: no build: run python3 tools/build.py (make play builds first)", file=sys.stderr)
        return 2
    disks = {k: v for k, v in (("flop1", a.disk), ("flop2", a.disk2)) if v}
    for p in disks.values():
        if not p.is_file():
            print(f"play: no such disk image: {p}", file=sys.stderr)
            return 2
    rc, verdict = session(ROM.read_bytes(), disks, extra, check=a.check)
    print(f"play: {verdict}")
    if verdict != "CANDIDATE":
        return 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
