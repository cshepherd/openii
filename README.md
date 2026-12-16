# OpenII ROM

Independently written, freely redistributable motherboard firmware for the
**enhanced Apple IIe** (65C02, NTSC, 128 KiB), assembled with Merlin32. The
specification and clean-room protocol are in [`OpenII-spec.md`](OpenII-spec.md).

> **This is the `netboot` branch.** It has no cassette support, so it is not
> a 100% compatible enhanced IIe ROM; `main` is. In its place the cold start
> can boot over the network from an Uthernet II or another W5100 card: see
> [`docs/netboot.md`](docs/netboot.md). Where this page speaks of cassette
> support, or of the contracts' count, it describes `main`.

> **Status: M5 in progress (corpus fixes); M4 BASIC and graphics done.** The image builds
> reproducibly, resets, and boots slot cards. Under MAME an unchanged Disk II
> card boots DOS 3.3 and ProDOS 8 (1.0.1, Users Disk) through their
> initialisation. BASIC is a port of Microsoft's MIT-licensed BASIC for 6502
> with the Applesoft-compatible statements, tokens, zero page, output formats
> and ONERR/RESUME written from the public manual. Lo-res and hi-res
> graphics work, including shape tables (DRAW/XDRAW, ROT=, SCALE=); SHLOAD,
> STORE/RECALL and cassette I/O report `?UNSUPPORTED ERROR`. The Monitor has
> the lo-res routines and PREAD. BASIC's output details and the fixed BASIC
> addresses DOS 3.3 and ProDOS's BASIC.SYSTEM call follow reference
> measurements made by a separate lab session (`docs/lab-brief.md`). DOS 3.3
> programs run on the candidate, and ProDOS 8 (every version in the owner's
> archive, 1.0 to 1.9) starts BASIC.SYSTEM: ProDOS checks $FB09-$FB10, where
> OpenII holds its own signature (basic.dos.004). In the lab's 46-disk ProDOS
> set every disk now ends on the same text screen and 40/80-column state as
> the reference, apart from the cursor's blink phase on one (basic.disks.002).
> The Monitor handles examine and
> dump, deposit, move, verify, G, I/N, hex `+`/`-`, register display, slot
> redirection, Ctrl-Y, line editing with escape sequences, and BRK reporting.
> The built-in 80-column firmware ($C300) has the documented control
> characters, escape codes and Pascal 1.1 entries, and the Monitor runs in 80
> columns. AUXMOVE, XFER and an interrupt handler that saves and restores the
> memory configuration (auxiliary memory, language card) are in place.
> All 97 code entries of the ABI are implemented, none a stub; the other 3
> are the enhanced-IIe identification bytes, which are in place. WRITE and
> READ use the cassette format and behaviour measured on the reference
> (monitor.cassette.001), and the Monitor's W and R commands call them. The Monitor's L command
> disassembles; there is no mini-assembler yet. The Monitor and the
> 40-column display live in $F800-$FFFF and the internal ROM only, so they
> keep working when a program replaces $D000-$F7FF in the language card,
> as DOS 3.3 does for Integer BASIC (reset.f8only.001; the build refuses
> code there that names an address in $D000-$F7FF). Integer BASIC from the
> DOS 3.3 System Master runs a program, lists it, and goes to the Monitor
> and back.
> **No compatibility is claimed:** 148 of 148 contracts and 0 corpus images
> have reference measurements, and all of the measured contracts pass.
> With no bootable card, power-on shows BASIC's prompt (CALL -151 for the
> Monitor), and Ctrl-Reset returns to it.

## Known incompatibilities

None at present. **neon** (corpus image 73078b2484c7) was listed here
from 2026-12-14: it adds up the bytes of $F800-$FFFF and takes their
exclusive-or, and goes on only with totals a few Apple ROMs have
(basic.corpus.026). Since 2026-12-15 the build's last step sets three
unused bytes so that the range has totals neon accepts, found by asking
neon itself on OpenII's own image (`tools/totalsweep.py`); the totals
entries in `abi/entries.json` carry the owner's approval.

## Build

Requirements: Python 3 (standard library only) and Merlin32 on `PATH` (or `$MERLIN32`).

```bash
python3 tools/build.py        # or: make build
```

Outputs in `dist/`: `openii-iie-enhanced.rom` (16 KiB, $C000–$FFFF),
`openii-cd.bin` / `openii-ef.bin` (8 KiB halves), `openii.sym` / `openii.sym.json`,
`openii-abi.s` (entry equates), `SHA256SUMS`, `build-manifest.json` (tool
identities, source digest, byte budget; no timestamps).

## Test

```bash
make test-unit       # ~3.5 min: CPU core, IIe model, build self-tests, firmware properties, harness self-tests
make test-contracts  # spec-section-8 contracts: PASS / FAIL / UNSUPPORTED, with reference denominators
make test-smoke      # scenarios on the simulator AND MAME; the two tiers must agree
make test-cpu        # Klaus Dormann's 6502/65C02 suites against the simulator's CPU (~40 s)
make gate            # everything; writes the local receipt .gate/<sha>.json
make play            # the latest build in a MAME window (DISK=image.dsk to boot a disk; a private copy)
```

The MAME tier needs MAME (`$OPENII_MAME`, `mame` on `PATH`, or Ample) and
**your own** `apple2e` ROM set (`$OPENII_MAME_ROMS`, default Ample's), which
supplies only the unchanged character and keyboard ROMs. See
[`docs/testing.md`](docs/testing.md).

## Layout

```
abi/entries.json        fixed-address ABI: name, address, stub/jump/inline/data
targets/iie-enhanced.json  image geometry, code regions, vectors, reference identifiers
src/                    Merlin32 sources (defs, text40, monitor (+ internal-ROM parts), lores, reset, text80 + $C3/$C800 code, inline entries, basic/)
third_party/BASIC-M6502 Microsoft's source as published, with PROVENANCE.md
tools/                  build, contracts, smoke, gate, cpu_conformance
harness/                65C02 core, IIe bus model, machine runner, MAME adapter + Lua probe
tests/unit, tests/firmware, tests/contracts, tests/smoke
docs/                   testing guide, learning log
```

## License

Original work is MIT licensed (see `LICENSE`). The BASIC core is ported from
Microsoft BASIC for 6502 (MIT, Copyright (c) Microsoft Corporation); its
notice is in `NOTICE`, which the build copies to `dist/NOTICE` and which
must accompany every copy of the image. Legal review comes before any
release (spec section 1).
