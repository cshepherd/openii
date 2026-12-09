# Microsoft BASIC for 6502, version 1.1: provenance

- Source: https://github.com/microsoft/BASIC-M6502
- Commit: 7460af2c03ae19c0e60ff327489229d2005b9357 (2025-09-03)
- Files here, byte for byte as published: `m6502.asm`, `LICENSE` (MIT,
  Copyright (c) Microsoft Corporation).
- SHA-256:
  - `m6502.asm` 8f9e48dcae34eefce0462f1e7c4379dfe2c8aa98c0b772041d9989b40bcbff3b
  - `LICENSE` 561ee3b30fa5ad0b65e542e85212960769eb9b26d68dca285b739486fa2ce10a

## How OpenII uses it

OpenII's BASIC (`src/basic/`) is a port of this source. `tools/msport.py`
translates it mechanically from MACRO-10 to Merlin32, with the conditionals
resolved for the source's own Apple configuration (`REALIO=4`); that output
seeded `src/basic/`, and every change since is OpenII's and is visible with
`python3 tools/msport.py --diff`. The parts Applesoft has and this source
lacks (Apple statements, graphics, the token layout, error trapping) are
written by OpenII from public documentation (`docs/sources.md`).

The MIT notice must accompany every copy of the image: `NOTICE` at the
repository root, and `dist/NOTICE` beside the built image.

Decision: the project owner chose this port over an original interpreter on
2026-12-09 (spec section 5.E names this source as a permitted input).
