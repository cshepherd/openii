# Learning log

Spec section 10 asks for a record to carry into OpenGS: contract counts, test
yield, failure categories, false positives, isolation incidents, bytes per
module, emulator discrepancies. Newest first.

## 2026-12-25 — basic.corpus.036: twenty addresses, and the room for them

- The lab ran the nine PDSOF programs that failed here: all nine work on
  the reference. Two (FP LISTER.EXP, DISK ARRANGER.EXP) were already right
  with 1.0 back at $E913. DYNOMATH, FILE CABINET, AMPERSAND UTILITIES,
  SHOPPING LIST's CALL -676, DISK MODIFIER's CALL -418 and LOAN DIRECT
  REDUCTION work with the entries added now. MEMORY SCROLLER does not yet:
  it also calls $FD96, which the answers name without an interface.
- Most of the BASIC entries cost nothing: laid in Microsoft's order, the
  routines fall on the addresses, and most of the JMPs that served the
  listed ones went. RUN, GOTO, RETURN, DATA and IF are one unit now; the
  collector is two, to start on $E484 and $E51B both. DYNOMATH showed that
  G had left two return addresses where the reference leaves one; our
  reading of FIREORGN's figures (basic.corpus.025 answer 5) had missed that
  the CALL's own address was among them.
- $F800-$FFFF took the longest: 48 bytes free, but none in a hole a unit
  fits. What told the way was a search over the units' sizes alone, outside
  the build: it named the one unit that could not be placed, then the
  splits that work. COUT1 and COUTZ run on from COUT, each on its entry.
- The 1,429 development images, 15 s each, against 1.0.6: all end alike.
  Of the 261 whose screens differ, 243 differ by the cursor's blink or not
  at all on a repeat; the rest are tickers, screens caught half drawn, disks
  known to break on the reference too, and Gumball's fill colour, which it
  takes from reading the ROM as data. No PDSOF program does worse.

## 2026-12-25 — before 1.0.6: a constant a program reads from the ROM

- All 1,429 development images were run for 15 s on v1.0.5's image and on
  main's. One ended differently, every time: mastertype2 (ff6001ec7af7),
  ?OUT OF DATA. It is a compiled Applesoft program that takes its loops'
  step, 1.0, from $E913 in the ROM; OpenII had its 1.0 there to v1.0.5 only
  because of the layout, and the compaction of 2026-12-20 (672b935) dropped
  that copy as a duplicate of EXP's. With 1.0 put back there in a copy of the
  image the program ran, which is how it was confirmed.
- FONE is at $E913 on purpose now (`*@at`), with a test. What the reference
  has there is not measured. " IN " (INTXT), which had moved into those
  bytes, went to const.s in $F800-$FFF9: BASIC's area has room only in
  holes of 1-3 bytes.
- The gate had passed: its contracts and tests never named the address.
  A layout change needs the corpus as well, against the last release.

## 2026-12-25 — Applesoft programs from the PDSOF disks: long lines were lost

- The owner pointed at eleven public-domain disks (PDSOF, 1985-87) as a
  test of Applesoft. By the corpus rule potpourri2 and utilities2 are held
  out and were only catalogued by file system; the other nine hold 126
  different Applesoft programs. Only those programs' text was looked at, no
  binary file and no DOS track.
- Found and fixed: **a line whose stored form (link, number, tokens, end)
  passed 129 bytes was dropped without a word**, typed or from EXEC. MAIN1's
  copy loop (STOLOP) counted down with DEY/BPL, as Microsoft's published
  source does whatever its buffer size (72, 81 or 240), since the first
  BASIC commit (2026-12-09), so in every release to v1.0.5. The disks hold
  809 longer lines, up to 237 bytes, in 123 programs. The loop ends on TYA
  now, in the same bytes. No other loop in BASIC counts that far by sign.
- What found it needs no reference run: the files were saved from real
  Applesoft, so typing a program's lines back must store the same
  bytes. 11,141 lines do; the 20 that do not were not typed in that form
  (blanks kept between tokens, a name with ON in it left whole). All 126
  programs LIST as their tokens say.
- A second kind of finding is for the lab: 21 ROM addresses these programs
  use that OpenII does not list ($D3D6 $D412 $D61A $D6A5 $D863 $D912 $D941
  $D9C6 $DA5B $DA7B $E1BC $E3ED $E73D $EAFB $EBB4 $F94C $FC55 $FD5C $FD78
  $FE5E $FFC7), from CALLs, the & vector, POKEd machine code and runs.

## 2026-12-20 — open.differences.006 and .007: $07F8, $05FB, G and L matched

- .006 measured three differences and left one point of each open; .007
  settled them, and the shape of each match came from those answers: the
  shift of $07F8 belongs to RDCHAR, G with an address sets $3A-$3B (so G
  always runs from there), and $04FB's bits decide the reset's $05FB.
- I had told the owner OpenII never shifted $07F8. It did, in GETLN after
  each key (text40.scroll.wide.001), as many times as the reference; the
  check I ran looked only at prompts waiting for a key, where the
  reference has already shifted and OpenII had not yet. The test that
  pinned the old place still passes: it counts shifts per line.
- Room was the hard part. $F800-$FFF9 had 50 bytes free, but in holes:
  26 bytes in holes of 1-4 bytes that no unit fits, and RDCHAR, pinned on
  $FD35, shrank the hole after it from 30 bytes (CLRCOL's, exactly) to 27.
  An exact search over the units and holes (not the build's packer)
  showed no packing at all for several layouts with 39-48 bytes of slack.
  What fitted: G's address taken in CXITEM (internal ROM) through A2PCG,
  so CMD_GO shrinks to a JSR and a JMP; L's through A2PC beside it; OUTF
  reads RD80VID with LDA, not PHP/BIT/PLP; SCROLLDN loses an INX; MONBAD
  jumps to OLDBELL; the dump loop loses its BRA; the reset's routine
  (rstcx.s) moves to the $C800 ROM. GETLN's own shift goes, and the three
  bytes it held stay in front of CROUT1 (GLREST's load moves up): GETLN's
  unit is laid around CROUT1 at $FD8B and CROUT at $FD8E, and without
  them it no longer pins, and 70 bytes go loose.
- Room after: pack 0 60 free (from 50), c8 2, c1 1, cx 8.
- Left out: the reference's first store to $05FB (the old CV), which
  nothing can see; no room in c8.

## 2026-12-20 — page crossings in timed loops, checked by the build

- The compaction's note: an intermediate layout put a cassette loop's
  branch across a page and only a script found it. `*@samepage` could not
  have helped: it steers the packer, and only for pack units, while the
  cassette modules and HFILLC sit in an internal region in source order.
- `*@nocross FROM TO`, in any source, now makes the build refuse a branch
  from FROM up to TO whose target is on another page than the instruction
  after it (the 65C02's extra cycle). The cassette (CASSW to CASSEND, a
  new label after CEDGE, 17 branches) and HFILLC (to HSHPC, 3) carry one.
  The paddle read is a pack unit, so it gets `*@samepage PREAD_I PREADZ`
  instead, which places it rather than only refusing; WAIT and BELLTONE
  are pinned inside one page and cannot move. The image did not change.
- Shown to fail (tests/unit/test_build.py): rows made by hand for the
  edge cases, a range in a scratch tree put around a branch of the real
  image that does cross (code not counted in cycles: the 80-column
  firmware, the disassembler), and a range naming no label.
- Then closed the gap that left: a pack's directive (`*@unit`, `*@at`,
  `*@samepage`) in a module no pack takes was passed over without a word,
  and so was a `*@` word the build does not know. check_directives()
  refuses both; none was in the tree. Shown to fail on a `*@samepage` in
  hgrcore.s, `*@unit`/`*@at` in cassette.s and a `*@samepge`.

## 2026-12-20 — open.differences.005: the Monitor's displays matched

- The follow-up asked the bare Return after an examine and a dot command
  as well as after a store, and one rule came back for all of them (see
  docs/sources.md). It also showed a difference nobody had asked about:
  the reference's address line starts with a carriage return even at the
  left, so every examine and dot display has a blank row after the line
  typed. OpenII's layout there came from the manual, and the examine
  tests had been written to it; they now assert the measured layout
  (`shown()` in test_monitor.py checks the blank row).
- The measured rule is simpler than OpenII's was. A1 is the next byte to
  show; the loop prints a byte and ends through NXTA1 (pack 0), which
  compares A1 with A2 and steps A1; an address line is XCRXD's carriage
  return and "AAAA-". The old code stepped A1 first, chose the address by
  the cursor's column, and copied A1 to A3 at the end. 31 bytes less in
  c8 (10 to 41 free).
- A consequence left open: G with no address after an examine now runs
  at the address plus one, since the examine leaves A1 there (as the
  reference does); what the reference's G does then is not measured.

## 2026-12-20 — $FE9E/$FEA1 and the reset's auxiliary writes matched

- $FE9E and $FEA1 (open.differences.004 answer 3) now take one read of
  $C015 for N, V and Z, then write $C007 and, unless INTCXROM was on,
  $C006. Their bytes had been shared with OUTPORT, SETVID, SETKBD and
  $FE8B, whose measured returns (Z set, N and V clear) and the reset's 35
  accesses had to stay: those now set the hook inside XOUT (internal ROM,
  where they already were; it falls through, no jump) and PORTY gives the
  flags with a BIT of a $00 at $FE9C. BASIC's PR# and IN# set a slot's
  hook inline. OUTPORT's file is four chained entries now (OUTPORT,
  MON_FE98, MON_FE9E, MON_FEA1: `falls_into`), so the tests can name them;
  $FEA1's tail (OUTSW) is a 13-byte unit. Cost: 19 bytes in pack 0, 12 in
  c8, 6 in pack 1. The first plan, which kept the switch-free hook code
  in pack 0 as a 19-byte unit, did not pack (a 17-byte text40 unit lost
  its gap).
- An older corpus test asserted Z set for every $FE9E/$FEA1 call, from
  the titles' returns; with no key yet typed the $C015 read is $00, so it
  still holds, and the new tests take answer 3's table by last key.
- The reset (rstc8.s) writes auxiliary $0400 twice between its $C055 and
  $C054: LDY the old byte, STA a test value (OpenII's $A5; the
  reference's is withheld) at 8 cycles, STY it back at 16, $C054 at 26,
  with NOPs for the spacing. 16 bytes in c8.
- Room left: pack 0 50, pack 1 49, c1 6, c3 0, cx 8, c8 10.

## 2026-12-20 — room from two outside reviews (GPTREV, GPTREV2)

- The owner allowed two reviews by GPT-6.3 Astra as inputs, both made
  from OpenII's own source, listings, tests and contracts. From the first
  (BASIC), only patch 01 was taken: FONE and TWOPI are the last
  coefficients of EXP's and SIN's polynomials, byte for byte, and HOME is
  dispatched directly. 13 bytes, pack 1 51 to 64 free. Its other patches
  were not taken: a tail call that makes the stack shallower at the input
  hook, error text packed at 5 bits (about 24,000 cycles more a message,
  and it relies on X and $5E surviving the output hook), and loops over
  the floating-point stack (arithmetic 1-2% slower).
- From the second (Monitor and internal ROM), its patch 01 less one
  change: 46 bytes, pack 0 36 to 69 free, cx 0 to 6, c8 0 to 3. The
  build reproduced the review's image hash before the change was taken
  out. Taken out: AUXMOVE and the dump sharing their end test through a
  subroutine, 12 cycles on every byte AUXMOVE copies, for 1 byte.
- What the 46 bytes are: the 80-column wrapper and OUTF share the column
  choice (COLIN80, c8), and the wrapper writes A' into the caller's slot
  at once, a byte less on the stack while it runs; INSLEN, L and S share
  one dispatch through BIT skips (RAM reads only; $F893 is still an
  RTS); PUTMSG and PRREGS share theirs; GETLN's Return goes straight to
  CROUT1; the Monitor's line input is GETLNZ; STOADV sorts by TAY's sign
  and PUTCTRL drops a redundant ORA; the slot signature fills the bytes
  after the cold start's JSR SLOTBOOT, which never returns; L and the
  mini-assembler share A2TOPC; the banner is drawn by its length, with no
  terminator; the mini-assembler keeps the CR's column in A4H (OpenII's
  scratch) in place of rescanning, and reuses X. COPYROW's loop is held
  to one page (`*@samepage`): an earlier repack put it across a page and
  the 40-column scroll ran past its limit. INITLR is pinned at $F8A9.
- Not taken: moving REGNAMES and HMTAB into the internal ROM (it trades
  7 internal bytes for 7 in pack 0, and the internal ROM is now the
  tighter), and a probe unit.
- Merged with our own pass over the internal ROM (an agent's, from
  ff6b9af; three-way, the overlaps resolved by hand: both had found
  C80GO/C80A and A2TOPC, which now lives once, in monc3.s). Its own
  savings: XFER ends in an RTI on each path; HOMECUR falls into PCR;
  IN80K sets M80's bit through PGOTO; MGETNUM counts from $FF; HPLOT's
  plot is HPUTT's, after HCALLX, so HPLOTC and its CXTAB slot go (OUTF
  takes slot $0A); the reset's window comes from WIN; LOAD's tail is in
  tapeio.s (pack 1); rstc1.s is merged into rstc8.s; PREAD80's and
  FOUT80's bodies sit in the $C3 page in place of jumps; the interrupt
  entries jump straight to MSTATE and RESTATE; cassedge.s, rstcx.s and
  cxcall.s moved so that the cassette code lies in page $C7. Three
  comments that were wrong are mended (READ's CXTAB number, HCALLX $30,
  where tapeio.s is).
- Altogether, from 16,033 bytes used to 15,951: pack 0 69 free, pack 1
  55, c1 6, c3 0, cx 8, c8 38.
- A bug found on the way and fixed: the Monitor's ctrl-E began its fresh
  line through pack 0's NEWOUT, with the internal ROM in, so with output
  on a card (PR#1) and the cursor mid-line the carriage return ran the
  internal ROM at $C1xx in place of the card's firmware. It goes through
  XNEWOUT now; a test (OpenII's own) watches RDCXROM at every output call.
- Not checked by the build yet: the cassette timing loops and HFILLC must
  not have a branch cross a page (an extra cycle); an intermediate
  layout did, and a script found it. `*@samepage` covers pack units only.

## 2026-12-20 — open.differences.004: measured, three points held for room

- Imported after one revision: the lab's first version quoted a
  parenthesised BRK that the import's code guard refused, and the owner
  approved a revision request rather than loosen the guard.
- Answer 1: eos_game_2's $80 is not RDKEY's; the cell is the reference's.
  Answer 2 puts the title's breaks down to S at the input hook (4 bytes
  deeper here after a BRK, 1 after $FF69): stack use, now with the owner.
- Answers 3-5 determine $FE9E/$FEA1's flags and switch accesses, the
  reset's two writes to auxiliary $0400 (invisible: the old byte goes
  back) and a bare Return after a store. All three were approved for
  matching and all three are held: they need about 60 bytes, where the
  $C800 and $C400 ROMs have none free and pack 0's 36 lie in gaps of at
  most 4. $FE9E/$FEA1 cost more than they look, because the bytes are
  shared with OUTPORT, SETVID, SETKBD and $FE8B, whose measured flags and
  the reset's 35 accesses must not move.
- The bare Return's rule is measured only after a store, and OpenII's
  display after an examine or a dot command comes from the manual.
  `open.differences.005` asks for those, so that one rule (and the
  fewest bytes) can serve all three.
- Next: a compaction pass of its own, measured, then the bare Return,
  $FE9E/$FEA1 and the reset's writes, in that order.

## 2026-12-20 — before 1.0.5: the 46-disk comparison (`basic.disks.004`)

- On the candidate at 2be9c4d (image sha256 5aba9d4b...), 45 of the 46
  disks give the reference's capture at 25 s, as at 99ca238; the 46th
  (the ProDOS 1.1.1 date prompt) differs only in the cursor's phase. No
  disk that matched before differs now. Ctrl-Reset at the four ProDOS
  BASIC prompts gives the same screen and switches on both machines. No
  ROM entry is named.
- New in the method: the hi-res page on show was compared too. On three
  disks the picture at 25 s differs only in how far the drawing or
  animation has got (on one they agree again from 28 s); they differed
  the same way at 99ca238, which compared only the text page and the
  switches. Pace, not outcome: a matter for the timing comparison
  ([basic.disks.timing.001](../tests/contracts/basic.disks.timing.001.json)).

## 2026-12-20 — $FDF0 under the firmware; the card holding OpenII's Monitor

- `open.differences.003` answer 3: $FDF0 with the 80-column firmware on
  writes $067B, $05FB, $057B, the cell, $057B again (and on a wrap $057B 0
  and $05FB, the next row), $04FB and $047B, in that order. A return reads
  the keyboard before $077B. OpenII wrote one byte. Now COUT1 reads
  RD80VID first, as the reference does in every call. On the 80-column
  display the character goes through HCALLX to OUTF (io.s), the
  firmware's output, which FOUT80 ($C307) shares. A character's switches
  are the answer's ten: $C01F, HCALLX's $C015 and $C007, STORECELL's
  $C01F, 80STORE on, PAGE2 read on and off around the auxiliary write,
  $C01F, $C006. On the 40-column display the store reads nothing more
  (PUTRAW stores directly), so one read of $C01F a character, as
  `monitor.prhex.entry.001` measured. COUTZ shares the code, with C
  clear for no mask.
- Answer 4: with a copy of the ROM's $F800-$FFFF in the card and the card
  read, the reference's firmware switches nothing. ROMIN now compares two
  bytes of $F800-$FFFF as it reads: the operands of the reset's two LDX
  #s, $30 and $32 (RSTSIG1, RSTSIG2). When they match, $F800-$FFFF is
  OpenII's, ROM or copy, and a BASIC call switches nothing, nor reads
  $C011/$C012 (`text80.basicout.entry.001`: two reads of $C01F and no
  more). Pascal's calls still switch. Answer 4(b), zeros in the card's
  $F800-$FFFF, is left: there the ROM is still switched in.
- Correction to the entry below: open-apple now comes back in X, which
  COUT1 keeps through the bell: the bell goes through COUT1 for its read
  of RD80VID.
- Stack use: $C307 now uses 10 bytes (the reference 8) and VERIFY 12 (13).
  Both are recorded under the ruling of 2026-12-18.
- Room was the work. $F800-$FFF9 had 39 bytes spare and still could not
  pack: an exact search over the units found no arrangement, because the
  free bytes were in pieces. Saved: COUT1 and COUTZ in one unit, OUTF's
  row through ROWCV, INITIO folded into RSTIO, open-apple in X, PUTRAW's
  direct store, one byte in PUTF. XNEWOUT moved to moncx.s in $C800,
  where only the internal ROM calls it. Moving TIO or RECALL's check into
  BASIC's $D000-$F7FF did not work: that pack needs about 40 bytes
  spare, and both packs are now split at every point that costs nothing.

## 2026-12-19 — the reset's I/O is the reference's

- `open.differences.003` answer 5: the hardware's reset puts 80COL,
  ALTCHAR, the memory switches and the language card back before the
  vector is read, and the reference's reset touches none of them. The
  simulator's reset now does the same (it had left 80COL and ALTCHAR to
  the firmware and the card write-protected), and the firmware's writes
  to $C000-$C00E and the card are gone. A program's JMP ($FFFC) no longer
  puts the memory switches back: the reference's would not either, and
  the old test of it was OpenII's own idea.
- The 35 accesses: LORES, PAGE1, TEXT; four calls into the internal ROM
  (HCALLX's read of $C015, INTCXROM, then SLOTCXROM on the way out): the
  first sets $04FB, INVFLG, $48 and the window and reads RD80VID through
  BASCALW; the next two are SETVID's and SETKBD's own; the last turns
  AN2 and AN3 on, reads both buttons and does the slot-3 and 80STORE/PAGE2
  steps. Its second half runs in $C800, which INTC8ROM keeps in sight
  while the slot ROMs are in: a read in the $C300 page first sets it.
  Open-apple comes back in C and is kept on the stack through the bell:
  no button is read after the tone.
- Room: 9 more bytes in $F800-$FFF9. HPENXY, there only for room and
  called only from hires.s, moved to $D000-$F7FF (47 bytes); the tables
  in hclr.s stay, since HPOSN in the internal ROM reads HMTAB. The owner
  ruled (2026-12-19) no reset helpers in $D000-$F7FF and no self-test for
  now; the internal ROM was always allowed.

## 2026-12-19 — open.differences.003: $FC68 held, ESC with $04FB poked

- **$FC68** (answer 1): with the keyboard latch at $8D, as in the lab's
  runs, OpenII already returns what the reference does, scroll or not,
  Y $28 included. A test now holds every register, CV, BASL and $2A-$2B.
- **ESC at the Monitor with $04FB poked** to $08, $09 or $3F, the
  firmware never started (answer 2): the reference takes the Monitor's
  escape mode (no '+', ESC K moves the cursor and it stays). OpenII took
  b3 of $04FB as "the firmware read this key", which a poke also sets.
  Now a key read through the Monitor's own input (the hook in page $FD)
  with b7 clear is the Monitor's: the firmware's output clears b3, so
  only a poke leaves it set there. The test goes in at ESC3, in the $C300
  page: ESCKEY in pack 0 could not take 8 bytes more (the packer found no
  gap for a 17-byte unit it pushed out). READ's byte input (cassin.s)
  moved to $C400 for the room. ESC3 sits after the page's chain of skip
  bytes into its LDX; my first try put the test inside the chain, and
  Pascal's init ran into it.
- The same answer showed one more difference, in the Monitor: a bare
  Return after a store prints from the store's address with no address
  before the bytes; OpenII prints from the next byte with one. Recorded
  as a question.

## 2026-12-19 — two of the left differences: $8A and READ's $2F

- **The garbage collector** set both bytes of its variable pointer to
  zero (the port's "FIX BUG" line), so it wrote $8A; the reference's
  collection writes $8B and not $8A (`basic.corpus.024` answer 1). It now
  clears the high byte only and tests that alone at the end of a pass: a
  variable's pointer is never in page zero. The test pokes $8A first.
- **READ's first edge wait** stored the input in $2F as it started; the
  reference writes $2F from the first edge on (`monitor.read.entry.001`).
  CFIRST now waits on the input's current level by its sign and stores it
  only at the edge; X is not counted there (its callers reset it). 15
  bytes more in the $C300 page, which has 1 left. Its 9 bytes of stack
  against 8 stay, under the ruling on stack use.
- Both new checks fail on the code before this change.

## 2026-12-19 — ROT='s fractions measured (`basic.hires.rot.002`)

- The lab drew one move at SCALE 64 (ROT 0-16) and 255 (ROT 8-16). The
  build matched all 26 lists, dot for dot and in order, before any change.
- The lists settle what `basic.hires.rot.001` left open: of every start
  from 0 to 255, only one half fits all 26, and of every value from 0 to
  255 for each of the 15 steps of the turn (one at a time), only the
  value OpenII uses. The OpenII-only test of the start is now a test of
  the 26 lists; a start of $7F fails 17 of them; the second step's value one
  less ($31) fails 3, and one of `basic.hires.rot.001`'s lists.
- ROT r and ROT 16 - r are not mirror images (answer 4), here too.

## 2026-12-19 — $F830 clears $07F8; $F000's whole zero result

- **$F830** (`basic.corpus.035` answer 6): the design of 2026-12-18,
  unchanged. VLINE's branch offset is $6D, ADC abs, which runs on at
  $F833; CLRSCR's first instruction is a jump to CLRFULL at $FA4C, and
  its bytes read from $F833 are a jump to F830X at $F9FA, which clears
  $07F8 and goes on as CLRSCR. VLINE keeps its 461 cycles; CLRSCR is two
  jumps (6 cycles) longer. The test takes the other screen holes as
  untouched and the bytes at $F830, $F833 and $F9FA; a mutant without the
  clear fails both.
- **$F000** (`open.differences.001` answer 4): the FAC exponent, $A2-$AC
  and ARG as measured ($00 $80 $00 $00 $00 $00), V clear: 18 bytes on
  $F000, on pack 1's new room. $A3-$A4 and $AB (working space and a
  withheld constant on the reference) are left $00; the FAC's mantissa
  (a withheld constant) is left as it was. Four mutants (no CLV, no $80,
  one byte short, the exponent kept) each fail the new test.

## 2026-12-19 — room in the packs: HPOSN and L's address to the internal ROM

- **The rule for a move.** Code goes from a pack to the internal ROM only
  if every caller already runs there, or calls it where the internal ROM
  is switched in anyway: a documented entry ($F5CB's HPENXY) or a routine
  that runs with the slots' ROMs in (XLDA1, XCOUT, ROMBRK) stays, or the
  move would add soft-switch accesses the reference does not make.
- **HPOSN (64 bytes) back to $C400**, from pack 1: HPOSC and the rest of
  the hi-res core call it there; HDOTB, its one caller in pack 1 (once per
  HPLOT point and line start, not per dot), through HCALLX ($2E). Pack 1:
  41 bytes free to 103.
- **L's address copy (10 bytes) into LISTC**, from CMD_LIST in pack 0;
  only zero page is written, now with the internal ROM in. The packer's
  own search said that 9 bytes off that unit let pack 0 take $F830's
  design.
- **The c1/cx pass's savings, applied** (2026-12-19's third pass): the
  mnemonic text one overlapped string (171 bytes to 127, no code), MNGRP
  and MNSEL re-laid (3), the operand suffixes printed as a message (8),
  CXTAB's slot $00 the JMP's own operand (2), I and N sharing a store,
  S's mode test, SHLOAD's five stores a loop, STORE/RECALL and the tape
  call sharing tests. $F88E's decoder takes 21 exception opcodes over a
  default per column (64 bytes): 139 cycles slower on average, $A9 186
  against the reference's 232 (`monitor.f88e.insds.001` answer 6, which
  leaves cycles out of what it compares). Its 80-column line clear (12 cycles a line more) was left.
- **search.s to $C100** for $C400's room. Free: $C100 20, $C300 16, $C400
  51, $C800 43; pack 1 103, pack 0 41.

## 2026-12-19 — ROT= in full

- The rule of the ROT= entry below, in the $C400 ROM: 63 bytes on the
  compaction just before (setup 19, a 17-byte sine table, a loop of the
  two fractions and a step routine); HDRAWB's rounding is gone. $C400 has
  5 bytes free.
- Tests read the contract: the manual's shape at ROT 4 and 8 in drawing
  order, all 68 one-vector lists at SCALE 2, 4, 8 and 16, the 64 SCALE 1
  bands (diagonals as two steps), ROT modulo 64. An OpenII-only test pins
  the fractions' start at one half, which the lists leave between 120 and
  135. Six mutants (a sine value, the start, the step order, the cosine's
  carry, fractions kept across vectors, no dot) each fail a test.
- Fixed on the way: the sine add assumed C clear, but the step routine
  returns with the move's C; the first throwaway build drew one step early
  on 6 of the 68 lists.

## 2026-12-19 — internal ROM compaction: 121 bytes, for ROT=

- **Why.** The full ROT= rule needs 63 bytes in the $C400 ROM, which had
  2 free; the packs can take one more unit of 12 bytes (pack 0) or 3
  (pack 1), so moving code out was no answer.
- **The 80-column code (c8.s, text80.s): 70 bytes**, and faster: an
  80-column character 336 cycles to 307, CR 596 to 577, an interrupt about
  19 fewer. Mostly shared tails and one-caller routines inlined (SCRCODE
  into PRINT80, MSTATE, STDSTATE and RESTATE into the interrupt handler),
  ROMIN returning an index so that ROMOUT needs no PHP/PLP, escape moves
  computed instead of tabled. A differential run against the old image
  (registers and P after every call, main, auxiliary and language-card
  RAM, the switches, every I/O access in order) differed only in stack
  bytes below S and in the data value of soft-switch writes, which the
  machine ignores.
- **The Monitor's c8 and c3 code and the hi-res core: 51 bytes.** The
  dump's three routines one loop; ctrl-P and ctrl-K entering PORTY as
  $FE95 and $FE8B do; MGETNUM's digit test in arithmetic (the same digits
  for all 256 bytes; V at return is now the stop character's ADC's, which
  basic.corpus.032 leaves unmeasured); HPOSC sharing the shape's ending.
  A black line in odd columns costs about 2 cycles a dot more.
- **cleowc.s moved from $C400 to $C800** (64 bytes; it is reached only
  through CXTAB, with INTCXROM on). $C400 now has 68 free, $C800 43, $C300
  16.
- A third pass (c1 and the rest of cx) found 138 bytes more, kept in a
  scratch copy: the mnemonic text as one overlapped string (44 bytes, no
  code) among them, and a table split that makes $F88E 139 cycles slower
  on average. Not applied.

## 2026-12-19 — ROT= to the nearest quarter turn

- **Which ROTs titles use.** A scratch probe counted A at each start of
  the shape code (`HDRAWB`) over the 1,429 development images at 30 s:
  28 draw shapes (4,724 draws), 25 with quarter turns only. Three use other
  ROTs, all at SCALE 1: secret_agent_mission_one ROT 1, and the two
  Spanish disks ROT 1, 20, 30 and 50. Only ROT 30 drew wrong (a quarter
  turn where the reference turns half).
- **Nearest, not truncated.** At SCALE 1 the reference's straight bands
  are 11 wide and centred on the quarter turns (`basic.hires.rot.001`
  answer 3), so ROT + 5, by sixteens, is exact there: 3 bytes in pack 1.
  It covers every ROT the titles were seen to use.
- **The full rule** fits all five answers: per unit of SCALE, a fraction
  gains the cosine and another the sine (256 x sin of ROT x 5.625
  degrees), both from one half and reset each vector; a carry steps one
  dot, the quarter turn's direction first, a dot plotted before each
  step. Written and checked in a scratch copy (68 one-vector paths, both
  manual-shape lists, 236 cases against the model), it is 63 bytes more in
  the $C400 ROM, which has 2 free. It waits for a title that needs it.
- **Tooling:** a single-address MAME read tap on $F607 or $C458 never
  fired; the full-range tap that `record_entries` uses, filtered for the
  address, did.

## 2026-12-18 — before 1.0.4: both comparisons clean

- **The lab's 46-disk set** on 99ca238 (`basic.disks.003`): 45 of 46 give
  the reference's capture at 25 s, the 46th differs only in the flashing
  cursor's phase; the eight cursor-phase differences of 676dd9e are gone.
  Ctrl-Reset at the four BASIC prompts is the same on both machines.
- **The 1,429 development images at 30 s**, v1.0.3 against 99ca238: 92
  failing and 91, none failing here that ran on v1.0.3. The first pass
  said 81: the corpus classifier still looked for the BRK line's old two
  blanks, so 52 titles stopped at a BRK were counted as the Monitor's
  prompt or as running. A fix that made the ROM print what the reference
  prints broke a tool that read OpenII's old output; the tool's test had
  only the old form. Both forms are recognised now (3a95cdb).
- **201 images show another screen at some sample** with the same outcome;
  51 only at 5 s, 94 the same again by 30 s. Every boot is about 11 ms
  longer since the reset's bell waits, as BELL1 does.

## 2026-12-18 — open.differences.002: the reset's bell, and an ONERR bug

- **The reset's bell** is BELL1 with its wait, before the jump through
  SOFTEV; the scroll is BASIC's, after it. I had read the last ticket's
  quiet stretch as the scroll ("nothing else is long enough"), and the
  lab's own reading, a wait, was right: the scroll is not in the reset at
  all. And 117,003, the figure in `reset.warm.basic.001` answer 7 called
  the prompt's first keyboard read, is a read before the scroll. The fix
  is one operand: JSR BELL1 for JSR BELL1_I.
- **ONERR's handler sets CURLIN from $F6-$F7.** The answer explained a
  byte ($DA's $00); the consequence is a real bug here. GOTO compares
  the target's high byte with CURLIN's to decide whether to search from
  the start, so with CURLIN left at the erring line a handler numbered
  below the ONERR, in a higher 256-block than the erring line, was never
  found, and the UNDEF'D STATEMENT error went to the handler again,
  forever. The three byte-pair copies are one loop now, 1 byte more.
  Found by asking about a byte in a pathological case.

## 2026-12-18 — open.differences.001: five of the open points matched

- **The ticket** (`open.differences.001`, seven answers) and a reissue of
  `basic.disks.001` (answer 6's line has four blanks after all: a copying
  error in the 12-10 ticket) imported with the owner's yes.
- **ONERR.** OpenII sent an error to the ONERR line only while a program
  ran; that test is gone (5 bytes). The forced line now hangs after a cold
  start, runs the handler when an ONERR has run before, and gives the
  plain message when the POKE is a line of its own, as measured.
- **VTAB's flags.** Z is set when the $C015 byte AND Y is zero, N and V
  are its bits 7 and 6. That explains basic.corpus.014's puzzle (Z clear
  for row 10, set for row 11): those calls had Y $06 and $00. VTABZ's
  ending now does `TYA / BIT RDCXROM`; SETWND enters it with A $00, so its
  Z is always set, as measured for HOME, CLREOP, INIT and SETTXT. It cost
  4 bytes in pack 0, which had none to give; IOSAVE written on its own
  entry, falling into IORTS's RTS (P11 of the compaction list), gave 4.
- **A harness fact the flags exposed.** $C015's low bits are the keyboard
  latch's, so a test's flags now depend on the last key. The lab's calls
  run from a typed line, the latch holding $8D; four measured contracts
  (CR, LF, TABV) and three tests only pass with that. The contract runner
  now starts each call with the latch at $8D (`LAB_LATCH`, with a unit
  test that fails at $00), and the tests that mirror those contracts set
  it; the VTAB test sets $00, the value every title's call had.
- **GETLN's N in 80 columns** came from the carriage return's output: the
  firmware returns N and Z from A. GETLN now ends with a jump to CROUT1
  instead of setting its own flags (4 bytes less), which also gives the
  measured C set after a scroll in 40 columns.
- **The BRK report** decodes the instruction at the address it shows: the
  seven opcodes asked for gave $F88E's bytes. The test that was OpenII's
  own is now a measured one.
- **$F000's zero result** in full is 15 bytes; pack 1 has 32 spare in
  pieces and does not pack with 7 more (only with a 35-byte unit gone).
  Three shorter forms tried (18, 16, 15 bytes, and a split into a 5-byte
  jump and a 13-byte unit), none packed. Left on the list.
- **The warm reset's order** is now known from its I/O: the reference
  scrolls in a quiet stretch before the tone and reads the keyboard 136
  cycles after it; OpenII sounds the tone first and scrolls after. Where
  the reference's bell sits is not determined, so no change yet.

## 2026-12-18 — USR's jump goes to $E199; $F830 worked out and found not to fit

- **$E199.** The cold start's jump at $0A-$0C goes there on the reference
  and PRINT USR(1) gives ?ILLEGAL QUANTITY ERROR (`basic.start.001`
  answer 5). Here it went to the error's own address, $E1A9, in the
  middle of the array code's 649-byte unit, which three entries pin. An
  entry of its own at $E199 would have cut that unit loose (the build
  then had a 400-byte unit and no gap for it). Instead the error's two
  instructions moved up 16 bytes inside the unit: they and the routine
  that steps to the next array changed places, BAD SUBSCRIPT reaches the
  jump by a branch where it skipped an LDX, and the byte that cost came
  out of the search (`LDA (LOWTR)`, `LDY #1` for three instructions). No
  bytes, two cycles fewer an array looked at. The log of 2026-12-12 had
  this down as "needs the group laid out again"; it needed 20 lines.
- **ComputerCrosswords does not enter $E199 on the reference**
  (`basic.corpus.006` answer 1 lists what it enters). It did here only
  while something before it went wrong, so the entry is for USR and for
  programs that jump to the error by its address.
- **$F830's write of $07F8** has a design now and no room. The branch
  offset at $F830 can be $6D, ADC abs, which runs on at $F833, and
  CLRSCR's first instruction can be a jump whose bytes read from $F833
  are another jump, to a piece that clears $07F8. Ten bytes in two
  pinned pieces. Pack 0 does not pack with them in any of 27 placements,
  nor with every compaction on file; it would with 17 bytes more gone.
  In docs/sources.md, with the list.
- **VTAB's flags** want the lab before code: N and V could be read from
  $C015, but the ending is shared with HOME, CLREOP and SETWND, and Z's
  rule is known for two rows only.
- **Fail-checks:** five breaks of the $E199 change, all caught (one new
  array case added first: a third array found past two others).
- **A ruling I made up.** Twice I told the owner the ONERR hang was "left
  by your ruling". No such ruling exists: an earlier summary's note
  "(owner's ruling)" meant the point was theirs to rule on, and I read
  it as done. Found when they asked about the hang and I looked for the
  ruling to quote. A ruling is cited from memory/ or the log, with its
  date, or not at all.
- **Seven questions to the lab** in `open.differences.001`, with the
  owner's yes: the reset's bell, GETLN's N in 80 columns, VTAB's Z,
  $F000, the BRK report at an address in RAM, the one BRK line with two
  blanks, and what the forced ONERR does when a handler line exists.

## 2026-12-18 — G's target two bytes higher on the stack; a fourth packing fallback

- **$FF70's S.** Through CALL -144 the reference's G reaches its target
  with S 4 below the entry's (`basic.corpus.025` answer 5); OpenII was 6
  below: the line's loop called a dispatcher, which called the handler
  through a three-byte jump of its own, which called the target. The
  handlers in the table are now entered by a jump: the mode is cleared
  before them and not after, and the one handler that read it from
  memory, the search, gets it in Y. Six bytes fewer (the jump's unit, and
  two of the mini-assembler's four pulls, which dropped a call that is no
  longer there). From BASIC the stack is 6 lower after the CALL, not 4:
  the answer's "4 lower than before the CALL" counts from inside $FF70,
  as FIREORGN's two figures show, and the CALL's own return address
  stays as well. The first test written took the sentence at its word and
  was wrong by those 2.
- **What is not known:** S when G is typed at the prompt. No answer gives
  it; here it follows from the same code.
- **The packer.** Two bytes saved in one unit and pack 0 no longer
  packed: 32 bytes to spare, 19 of them in gaps of 1 and 2 bytes, and
  none of the three fallbacks found the fit (13 s for the last one to
  give up). A scratch solver from the BRK work had said for days which
  changes would pack; it is now `pack_bins` in `tools/build.py`: the gaps
  smallest first, each given a set of units, fullest first, going back
  when the rest cannot be placed, and never searching a gap twice with
  the same sizes left. It packs this case at once and says no to 258
  variants that do not fit in 0.02 s each. It is not the whole answer:
  pack 1's case of 2026-12-13 is beyond its budget, and `pack_tiers`
  still does that one. The committed source builds to the same image with
  it.
- **Fail-checks:** five breaks of the dispatch. Three caught at once; one
  refused by the build; one survived (the search given no mode in Y: the
  place on the line happened to serve as a mode in every test) and got a
  test, marked as OpenII's own since no answer has an S late on a line.
  Seven breaks of `pack_bins`: six caught; the seventh (units left when
  the gaps run out taken as a fit) cannot happen, since the bytes to
  spare are counted down gap by gap, so it changes nothing.
- **$35 after READ, corrected below**, was a reading error of mine and
  never a difference.

## 2026-12-18 — the tool's 13 points matched; the BRK line was two blanks short

The 13 differences `tools/answers.py` left outside the owner's ruling are
matched, and a fourteenth it could not see until it read the screen.

- **$2A after CLREOL and CLEOLZ** is the Y they were called with (three
  measured values). Two `STY $2A` in the entries' 12 inline bytes, which
  held a call and a transfer that moved into a shared routine (CLRCUR,
  falling into CLEOLZ past an `LDY #0`): one byte more in all. GETLN's
  $03 came out right without being aimed at, which is the best sign the
  reading is the reference's.
- **$C305 with the firmware off** sent the column and the row out to
  three screen holes; the reference writes none of them. WRAP80 tests the
  function and bit 7 of $04FB before the holes are written: 9 bytes in a
  space with none free. They came from moving MSKIP (9 bytes, the
  mini-assembler's) from $C800 to $C400: code reached through HCALLX runs
  with the whole internal ROM in, so it can live in any of its regions.
  A first version moved the input hook's return there too and saved three
  bytes; five measured tests failed, since the hook goes back before the
  key is waited for, not after.
- **The tool did not read the screen**, on the ground that the tests do.
  They did not: the BRK report's test asked for '0304-' and 'A=42' on one
  line. With the text cells compared (48 contracts, about 2,000 stated
  cells) one row differed: the reference prints four blanks between the
  address and the registers and OpenII printed two. 91 measured lines in
  three tickets have four; one line in `basic.disks.001` answer 6 has
  two, which is where the two came from. That one is taken to be the
  lab's transcription; the exact columns are in
  `monitor.brkdef.entry.001` answer 3.
- **The BRK report's scratch bytes.** $2E $82, $2F $02 and $2A $20 are
  what $F88E leaves for a $20, and the line's first eight columns are a
  row of L's. So the report is read as decoding the instruction at the
  address it shows; Y is 0 from there, which gives the measured $35; and
  the registers' routine sets $40-$41 to the save area. The measurement
  had $3A-$3B at $FF00, so the three bytes are the reference's own
  instruction there. OpenII's $FF00 is the operand of READ's `LDX`: the
  cassette read's number in the internal call table, swapped with the
  search's to make it $20. That is a byte arranged to equal one the
  reference is inferred to have, from a measurement and not from the ROM;
  it is written down in docs/sources.md as such, and it is the owner's to
  undo.
- **Room.** The report grew by 5 bytes at a pinned address, and the
  packer found no place for the rest: 36 gaps, 42 units, 25 bytes free
  and every large gap filled exactly. A size-only solver in the scratch
  directory (bin completion, under a second) said which of the
  compactions on file would let it pack: the HOME and SETWND ending in
  VTABZ's (7 bytes), and nothing smaller. Asking the solver before
  building saved a 14-second failed search per try. INIT and SETTXT now
  use the stack as the reference does, by the way.
- **Recorded list:** 25 differences in 21 contracts, all of the two kinds
  the ruling leaves. Unit tests 25 (were 19).
- **Fail-checks.** 24 one-line breaks of the firmware changes in scratch
  copies: 20 caught at once, one refused by the build. Three survived and
  each got a test: HOME's Y on return was asserted by its contract and by
  no firmware test; which bit of $04FB the new gate reads is not measured
  ($FF and $F7 have both), so it is pinned as OpenII's own; and the R
  command was covered all along, by a module the run had left out. 25
  breaks of the tool: all caught.
- **Not done here:** the answers of the other 155 contracts are still
  read by nobody but a person.
- **One listed point was never a difference.** "$35 after READ is $3A on
  the reference and $2C here" came from the hand reading of
  `monitor.cassette.001`: its entry is WRITE, its answer 4 describes READ,
  and the two were compared with each other. A real READ leaves $3A here
  too; the round-trip test asserts it now. Free prose read by hand was
  the weak part of that pass, as this shows from the other side.

## 2026-12-18 — the comparison with the answers, as a tool

The script of the entry below lived in the scratch directory, where a
reboot would have taken it. It is `tools/answers.py` now.

- **What it judges:** for each contract whose answers follow the per-entry
  template, the bytes written below $0800 (a value that ends differently, a
  byte changed here that the answer does not list), the stack's working
  space, S while a key is waited for, the switches afterwards. Cycles are
  printed and not judged. 40 differences in 26 contracts on this build.
- **A recorded list, held by a test.** `tests/answers-known.json` has those
  40; a unit test fails when one comes, goes or changes, so a matched point
  cannot stay on the list in docs/sources.md unnoticed.
- **A ruling while it was being written** (owner, 2026-12-18): stack use
  inside the entries, and the Monitor's key wait running with INTCXROM on,
  stay as known inconsistencies for now; it is not certain they affect
  compatibility or what a user perceives. S at that wait is read as part
  of the first. 27 of the 40 are of those kinds. The list records them by
  contract and without figures, so a compaction that moves a routine's
  stack use by a byte does not fail the suite, and an entry that starts or
  stops differing still does. That leaves 13 to match: $2A, the BRK
  handler's scratch bytes, and the three screen holes $C305 writes.
- **Strict about the template.** One answer (C3INIT's) lists its writes in
  prose. A lenient parser would have read half of it and reported the other
  half as bytes OpenII alone writes; the first run of the scratch script did
  just that. A list with one item out of form is refused whole and counted.
- **Fail-checks:** 18 tests, eight of them failing cases made by changing
  one statement of a real answer. 14 one-line breaks of the tool itself, in
  a scratch copy: all caught.
- **Still open:** the 155 contracts whose answers are free prose. No script
  reads those.

## 2026-12-18 — the per-entry answers compared value by value; the bell's wait

The entry below ends on a lesson: the list of differences is complete only
against the answers themselves. This is the first part of that pass.

**What the runner never compared.** tools/contracts.py holds a candidate to
a ticket's `observed` block: registers, flags and a few bytes. The 943
answers are prose, and nothing reads them. A cross-reference of the tests,
the sources and docs/sources.md showed 81 of the 203 contracts named in no
firmware test, and answers no test cites in 98 more. Citation is not
assertion, but it gave the scale.

**The 48 per-entry contracts share a template**, so they could be compared
by a script: every byte written below $0800 with its value before and after,
the stack's working space, the soft switches afterwards, the cycles. The
script (scratch, not in the repository) pokes the lab's starting values,
enters with the lab's S, runs the contract's own setup on the build and
compares. First run, two false alarms from the comparison itself: the
harness entered with S $FF where the lab used $F0, and zero page started
from a different state than the lab's machine had after its own start-up.
Both were fixed before any result was believed.

**Found, all measured, none listed before** (now in docs/sources.md):

- the Monitor waits for a key with INTCXROM on (RDCXROM 1); here off;
- $2A holds the caller's Y after CLREOL and CLEOLZ; not written here;
- six scratch bytes after the default BRK handler;
- $C305 with the firmware off writes three screen holes here that the
  reference leaves;
- $35 after READ;
- the stack's working space: 18 of 41 entries equal, 12 deeper here, 11
  shallower;
- the bell (below).

**Matched: the bell's wait.** BELL1 took 104,848 cycles here and 115,964 on
the reference, with the first speaker access at 11,664 where OpenII's came at
548 (monitor.bell1.entry.001 answer 1). $FBE2 was measured without it
(basic.corpus.003 answer 4: about 102,000). WAIT's public formula gives
11,117 cycles for A = $40, and LDA #$40 / JSR WAIT is five bytes: exactly the
room between $FBDD and $FBE2, where the build had a three-byte jump and two
dead bytes. With that, BELL1 is 115,964 cycles, first access at 11,664, last
14 before the return: all three equal. COUT1's ctrl-G goes through $FBDD
(116,033 against 116,055 measured). The fix cost two bytes that nothing
else could have used. OpenII's own: the 80-column firmware's ctrl-G is the
same bell. Left open: the reset's bell has no wait here; the one figure
there (117,003 cycles from the reset to the first keyboard read, against
125,603 here) does not say.

**Fail-checks.** Six one-line changes to the bell, all caught: the wait
halved, the wait one step longer, COUT1's and the firmware's bell without
it, the tone one toggle short, the half period longer.

**Why the bell hid.** Its test asserted "more than 50 toggles in under
200,000 cycles". That passes for almost any bell. The measurement had been
in the repository since the entry contracts came in; the assertion was
written before it and never tightened. Lesson: when an answer arrives, the
loose test that predates it has to be rewritten from the answer, not left
passing.

**Not done.** The other 155 contracts' answers are free prose and were not
compared. Tests: 3 new or tightened (1086). Free: c1 7, c3 4, cx 10, c8 0;
$F800-$FFF9 25.

## 2026-12-18 — one list of differences; the column when CH and $057B disagree (text80.column.001)

**A count that was not a list.** The reply drafted for issue 3 and a
sentence in docs/sources.md said two measured points were all OpenII did not
match. The owner asked for "the last known difference" to be resolved, under
a mission to resolve every one. Before answering, the claim was checked
against the source comments, the tests marked as OpenII's own, the entry
table and the whole of this log: ten points on the current build, ten more
recorded here as left and never rechecked, and the ones withheld or ruled
on. The two were only the two newest. They are one list now, "Measured and
not matched" at the end of docs/sources.md, and a point leaves it when a
test asserts the measured value. Lesson: "N remain" is a claim about the
whole record; it has to be counted from a list, and the list has to exist
before the sentence does.

**The two, matched** (contract text80.column.001, three answers):

- *The firmware on, the display at 40 columns* (its own ESC 4, or 80COL
  switched off by POKE 49164,0). The escape moves change $057B and leave CH
  and $047B; the '+', the cursor and the next character go to $057B's
  column in main memory; CH follows after that character. The cursor is the
  cell's own character in inverse ($1D over the ']'), not always $20.
  OpenII moved CH with $057B.
- *The firmware never started, $04FB poked.* The Monitor's key wait writes
  the cursor's column and row to $057B and $05FB for $00, $01, $08, $09 and
  $20, and for none of ten other values; the output never writes them;
  $047B is never written. PR#0 writes them once more as it turns $00 into
  $FF (text80.quit.001 answer 4(b)). OpenII wrote neither. Which bits of
  $04FB count (7, 6, 4, 2, 1 clear) is OpenII's reading of fifteen values,
  and is marked so in the tests; each of the five bits has a measured value
  that isolates it.

**How.** Every key is its own call through WRAP80, so the wrapper is where
the column is decided. It keeps the CH it was called with on the stack. A
key wait never writes CH; escape mode takes its column from $057B and does
not look at CH; when escape mode ends, CH goes back as it came and $047B
takes that value, so the next call does not read the stale CH as an HTAB.
$057B is written on the way in only on the 80-column display. Dead ends, so
they are not tried again: telling "after escape mode" from "after HTAB" by
bit 3 of $04FB or by which of the three bytes are equal; reading the next
key inside the same call; a helper in the internal ROM for the Monitor's
wait (no room there either).

**"27 bytes free" was no room at all.** The first build failed: a 13-byte
unit fit no gap in $F800-$FFFF with 138 bytes nominally free, and a search
of 40 million steps found no packing. The pack's free bytes are what is left
between pinned entries: 19 gaps of one and two bytes. Room came from three
compactions that an earlier pass had verified and not applied: the hi-res
pen's row (3 bytes, checked for all 65,536 values of $26-$27), the
Monitor's W and R (3), and OLDRST sharing $FF65's bell (4). $C800 is now
exactly full: 2047 of 2047. Lesson: for a pack, the figure that matters is
the largest gap, not the sum; docs/memory-layout.md lists the gaps.

**What it cost.** An 80-column character through COUT takes 336 cycles, 321
before (the reference: 274, basic.disks.timing.001). The output's column
and row out now call the routine the Monitor's wait and PR#0 use, which
saved the 5 bytes the wrapper needed. A variant that won the cycles back
(no $057B write as a key wait starts) broke a measured value, $057B $4F
after the Monitor's ESC J in 80 columns (text80.esc.hooked.001), and was
dropped.

**Caught by the tests that were there.** Two regressions on the way, both
on measured values: $057B written as the stale input hook's last key wait
starts after PR#0 (text80.window.002 answer 1 has 0 there), and $047B left
after ESC ctrl-Q (text80.quit.001 answer 1 has 1).

**Tests.** 17 new in test_esc80 (154 in the two 80-column modules): the two
displays of answers 1 and 2 as rows of (CH, $057B, $047B) and cells, the
fifteen values of answer 3, PR#0's two holes, and five of OpenII's own. One
more in test_monitor for $FF59 (below). 1084 in all.
Three slips in the new tests themselves: GET typed as a direct command
(it is none), a tuple that read CH before the key it was meant to follow,
and ESC K pressed under values where the lab had not pressed it.

**Fail-checks.** 36 changes of one line each, in scratch copies: 35 made a
test or a contract fail. The one that did not was OLDRST without its bell.
$FF59 had a contract (hooks and prompt) and no firmware test at all; it has
one now, and the same change fails it. The other compacted routines were
covered: each change to the hi-res pen failed four to six tests, each to W
and R one to four.

**And the new test found a difference nobody had listed.** Written from the
contract's answer, it asserted S $E4 while the Monitor waits for a key (12
below the caller's; monitor.oldrst.entry.001 answer 2, and the same figure
in monitor.brkdef.entry.001). OpenII has $E5, as it had before this change.
The audit two paragraphs up missed it because it read comments, marked
tests and this log, and this value was in none of them: only in an answer
no test had ever been written from. It is on the list now, and not
asserted. Lesson: the list is complete only against the answers
themselves; a ticket's every measured value needs either an assertion or a
line in the list, and that pass over all 203 contracts has not been made.

**Found while writing the tests, not measured, and worse than before:**
with the firmware never started and $04FB poked to a value with bit 3 set
and bit 7 clear ($08, $09, $3F), ESC goes to the firmware's escape mode,
because bit 3 is how OpenII knows the firmware read the key. A '+' shows,
ESC K moves $057B, and the Monitor's next wait puts the cursor back at CH.
Before this change CH moved too and the move was kept. The lab pressed ESC
there with $00 and $FF only. Nothing tells the two states apart but the
hooks, and under a DOS not even those. It is in docs/sources.md as a
question for the lab's next ticket.

**Isolation.** No reference ROM, listing or trace was read; every fact is
from the three answers of a ticket the owner reviewed. Free now: c1 7, c3 4,
cx 10, c8 0; $F800-$FFF9 27 in gaps of one and two bytes; the rest 47.

## 2026-12-17 — Pascal's status and read keep the caller's flags

A comment in text80.s said "status and read leave V to the soft-switch BITs,
where the reference keeps the caller's: not matched". Reading
basic.corpus.014 answer 7 again showed three differences, not one, and all
three had been measured since that ticket came in:

- status request 0: V as the caller had it ($77 from P $E7);
- status request 1 with a key waiting: N, V and Z set for 'Z' (P $F7), the
  flags of a BIT on the keyboard with A $01; OpenII returned N and Z from A;
- read: V *and C* as on entry ($75 from $E7); OpenII returned C clear.

They came from one cause: the four Pascal entries shared WRAP80, whose
soft-switch BITs, column compare and final PLA decide the flags. Init and
write set every flag themselves, so only the two that do not were wrong.

- **The fix is less code, not more.** Status and read no longer go through
  WRAP80. Status is eleven instructions in the $C3 page; read is a loop in
  $C800 behind a JMP, clearing the strobe with a write so that V is not
  touched. The answer's cycle counts settled the shape: 19 cycles for
  request 0 and 29 for request 1 leave 7 and 17 after the caller's JSR and
  the RTS, which is TAX and a taken branch for the first and no room at
  all for a wrapper in either. Both figures are met exactly and asserted.
- **What changes that was never measured** (marked `@openii_only`): the two
  entries write no screen hole now, $07F8 and CH included, and no longer
  switch the language card for the call. With 19 cycles the reference
  cannot be writing holes in status; for read nothing says either way.
- **Room:** the $C3 page needed 14 bytes: HOMECUR went back to $C800 and
  XSPC moved there from monc3.s. Free now: c1 7, c3 4, cx 10, c8 27.
- **Fail-checks:** the new tests fail on the code before (five of them).
  Twelve mutations: eleven caught, and one by nothing: ctrl-Y not setting
  the column. Its test read CH, which is 0 on the 80-column display
  whatever the column is; it reads $057B now and prints a character there.
- **Lesson:** "not matched" notes in comments rot. This one named one flag
  and hid two more behind it; the list in docs/sources.md did not have it
  at all. A measured difference belongs in one list, with the answer's
  number, and that list is read again whenever a ticket is.

## 2026-12-17 — The Monitor's key input in 80 columns; ESC ctrl-Q with bit 7 set

The entry below left two measured points "not matched for want of 12 bytes
in one piece in $F800-$FFFF". Both are matched now, and nothing was dropped
to do it.

- **Matched: the Monitor's key input on the 80-column display**
  (text80.quit.001 answer 6). KEYIN ($FD1B) tests the 80-column switch and
  hands over to the firmware (function 0, KIN80): the cursor is the cell's
  inverse form, steady, in the cell $057B names; CH is left alone while it
  waits and reads 0 after the key; $04FB is not touched, so escape mode
  stays the Monitor's and moves by CH. That is why ESC J at a prompt goes to
  column 79 of the row above and ESC K to column 1: all eleven measured
  rows of CH, $057B and CV are asserted.
- **Matched: ESC ctrl-Q with bit 7 of $04FB set** (answer 5). After POKE
  1275,255 with 80 columns on the firmware's escape mode still answers the
  ESC; of its own codes only ESC ctrl-Q acts: $FF becomes $F7 ($89 $81), a
  backslash is left under the cursor, nothing else moves. After that the
  ESC is the Monitor's.
- **Matched on the way** (text80.esc.hooked.001 answer 2, text80.window.002
  answer 3): CH reads 0 while the firmware waits for a key on the 80-column
  display; its escape moves change $057B and leave CH 0; ESC 8, acted on or
  not, leaves CH the column. Before, CH was the column during every wait.
- **A bug only the new test found.** ESC ctrl-Q's new tail ended `CLC` /
  `JMP STORECELL`, and STORECELL sets the carry on the 80-column display:
  escape mode went on, the next ESC ended it and the J after it was typed
  as a letter. Every byte the first test read was right ($F7, the
  backslash, the cursor); the test that pressed two more keys was not.
  Lesson: a state that says "escape mode is now X" needs a key pressed in
  it, not a look at the bytes.
- **Room.** HEAD had 23 bytes free in $F800-$FFF9 in 13 gaps, the largest 4;
  the branch needs 12 in one unit (17 with the guard below). An exact
  search over the packer's units and gaps (42 units, 37 gaps after the
  pinned ones) showed that with 20 bytes free no placement existed at all,
  so a better search would not have helped: bytes had to come out of the
  pinned units, where they join a neighbouring gap. They came from GETLN
  (8: GETLN1 enters through the left arrow's test, a cancelled line goes
  back through GETLNZ), the Monitor's command loop (8: the dispatch falls
  into HCALLX, and CXCMD stores the mode itself), XLDA1 and XLDA1Y as one
  unit (6), and four single bytes. Now 32 free with the new code in.
  The firmware's side cost 18 bytes in $C800 and was paid there first
  (WRAP80's tail, ROMOUT, CXPRIN, one control table for BASIC and Pascal,
  an index table for the escape codes); then two reviews of the internal
  ROM and of $F800, by agents told not to change behaviour, found about 130
  bytes more. Only what was needed was applied, each change checked
  against its callers: the mini-assembler (20), the lister (9), the tape
  length loop (7), the dump (3), the search (2). Free now: c1 7, cx 10,
  c8 22, c3 0.
- **OpenII's own, marked in the tests.** The Monitor's 80-column cursor is
  the inverse form whatever the cell holds (a space and a backslash were
  measured). $047B after ESC 8 is the column. With a card's ROM switched in
  at $C300 (SLOTC3ROM) KEYIN keeps its own cursor: the firmware cannot be
  reached there, and a program that turns 80COL on for double hi-res with
  such a card would otherwise jump into the card.
- **Fail-checks.** 42 source mutations, one at a time, each with the tests
  and contracts that should catch it. Six were caught by nothing at first,
  and each has a test now: the Monitor's own ESC ctrl-Q leaving a
  backslash too (two ways), ESC E and ESC F swapped (no test told the two
  clears apart, in either escape mode), the mini-assembler's caret for an
  operand with no number, S over a range that begins with the dot, and a
  command of the Monitor's table leaving its mode behind. The last four are
  older than this change; the compaction touched their code, so they had
  to be shown. Run one after the other the mutations took over two minutes
  each; the tree copied five times without its git data builds to the same
  image, and the five copies ran them in parallel.
- **Still measured and not matched.** (1) With $04FB $00 and the firmware
  never started, the reference's 40-column routines write $057B and $05FB
  (text80.quit.001 answer 4b): which routines, and when, is not measured.
  (2) With 80COL switched off by a POKE while the firmware is on, ESC J and
  ESC K move $057B and leave CH 1 there; here CH moves too
  (text80.esc.hooked.001 answer 4; not listed before, found on reading the
  answer again). Both need one more measurement before code.

## 2026-12-17 — IN#0 keeps the firmware's input; PR#0 with $04FB poked (two of the four left)

Issue #3's reply listed two known differences; the entry below lists four
measured points not matched. Two are matched now, two are not, and the
reasons are different from "no room" this time.

- **Matched: IN#0 with the firmware on** (text80.window.002 answer 3,
  text80.quit.001 answer 4c, 4d). $38-$39 are 05 C3 inside the line and at
  the next prompt, 80 columns stay, and the Monitor's 0 ctrl-K does the
  same. Every $FE8B and $FE95 now goes through the internal ROM (XINP and
  XOUT, HCALLX $2C and $2A): they pick the hook's bytes and jump back to
  OUTPZ or OUTSET in $F800-$FFFF, which the caller came through, so it is
  readable. $FE8B's eight fixed bytes hold six; the pack's unit is 12
  bytes as before. SETKBD is LDA #0 falling into $FE8B, so it follows.
- **Matched: PR#0 with the firmware never started** (answer 4b). A POKEd
  window, the hooks and the screen are left whatever $04FB holds; $04FB
  stays at $FF and at $57, and $00 becomes $FF.
- **Two readings, OpenII's own and marked so in the tests.**
  1. "The firmware is on" is bits 7 and 6 of $04FB both clear. Measured:
     $01, $09 and $00 count as on, $FF and $57 do not. $57 has bits 6, 4,
     2, 1 and 0; bit 2 is set by ctrl-O in 80 columns (inverse) and bit 0
     is MouseText, so neither can mean "off"; bit 6 is the one OpenII's
     own code never sets outside Pascal's GOTOXY. Bit 4 or bit 1 would
     fit as well.
  2. A quit converts the screen and sets the full window only while
     80STORE is on. That fits the never-started case (window left), ESC
     ctrl-Q with 80COL alone switched off (it does set the width:
     esc.hooked answer 4) and every quit from 80 columns. It also changes
     one unmeasured case: a quit from the firmware's 40 columns (after
     ESC 4) with a window POKEd leaves the window now, where it set the
     full one before.
  Not measured at all: IN#0 with $04FB poked and the firmware never
  started. With $00 OpenII points the hook at $C305, as its reading says.
- **Room, with nothing dropped:** 37 bytes out of the $C800 code, none of
  it a change in behaviour. The interrupt and BRK paths shared a
  13-byte switch from the auxiliary stack; one copy stays, and C carries
  "a BRK" across it (12). BRK's frame copy read page 1 in two branches;
  it selects the main page again after either (5). The state byte's
  language-card bits: ORA #$0C then EOR #$06 for bank 2 (4). RESTATE
  takes bits 6, 5 and 4 by shifts (4). The wrapper's input and output
  tails are one, split at the end (2). Pascal's GOTOXY subtracts its bias
  once (4). The mode-bit setters fall through BIT-absolute skips (6).
  And 2 bytes in the full $C400 region for the second table entry: the
  banner's ORA #$80, which did nothing (ASC "..." already sets bit 7).
  $C800 has 5 bytes free again; $F800-$FFFF has 23 (2 more: the spare
  bytes in $FE8B's slot).
- **Still not matched, and why.**
  1. The Monitor's own key input with 80 columns on (answer 6). It needs
     a test of the display and a jump in the key wait: 12 bytes in one
     unit in $F800-$FFFF. Tried: the packer cannot place the units any
     more ("14 bytes fits no gap; largest gap left 13"), with 23 bytes
     free in 13 pieces of at most 4. It also needs about 14 in $C800.
     With IN#0 matched, the state is reached only by storing $FD1B in the
     input hook with 80 columns on, or through 2.
  2. $04FB poked to $FF with 80 columns on (answer 5): ESC ctrl-Q leaves
     $F7 and a backslash under the cursor. What happens inside is not
     known from the answer, so there is nothing to build but a copy of
     its symptoms.
  3. With $04FB $00 and the firmware never started, the reference's
     40-column routines write $057B and $05FB.
- **Room that is there for the next one.** The Monitor's ctrl-P and
  ctrl-K (CXPRIN, moncx.s) store $Cn00 themselves for slots 1 to 7 and
  call SETVID or SETKBD for 0. Calling $FE95 or $FE8B for every slot
  would do the same in 12 bytes less, at the price of $3E taking the slot
  number. Not done: nothing needs the room yet.
- **Shown to fail:** 35 single changes, each caught. Fifteen in the new
  code (IN#0 always the Monitor's, the firmware's for any slot, blind to
  bit 7 or to bit 6, the wrong low or high byte; PR#0 blind to bit 6 or
  7; the slot lost across the cut; the quit converting with 80STORE off,
  or never; the returned A, the flags, $3E; $FE8B setting the output
  hook) and twenty in the compacted code. Two of the twenty were caught
  by nothing at first: a BRK taken while the auxiliary stack is in use
  had no test, before the change or after it. It has one now
  (test_brk_on_the_auxiliary_stack, OpenII's own: the manual gives the
  protocol for interrupts and no measurement covers BRK there), which
  passes on the code as it was and fails with either change. A first run
  also reported six uncaught because it ran the wrong module for the
  interrupt code: check which module holds a path's tests before reading
  a zero. The build's own self-test for a local label defined twice
  planted a second `:main` in the BRK handler, which no longer has a
  first; it plants `:copy` now.
- **A question worth a ticket, if the owner wants one:** PR#0 and IN#0
  after POKE 1275 with one bit at a time ($40, $10, $04, $02, $80), the
  firmware never started; PR#0 after ESC 4 with a window POKEd; and what
  a Return typed after ESC ctrl-Q does when $04FB was poked to $FF. No
  contract is written for it.

## 2026-12-17 — text80.quit.001 answered: ESC ctrl-Q cancels the line; what is left

The ticket came back the same day (six answers, owner-reviewed, imported).
The assert is the reference's now: the full window, CH 1, CV 7, the
Monitor's hooks, $04FB $FF.

- **Right before the answer came:** both quits keep each row's first 40
  characters and leave auxiliary memory alone; the full window comes back,
  from a window too; ctrl-U in every measured case (the values at the next
  prompt, both hooks inside the line, the column kept); the Monitor's
  0 ctrl-P is PR#0; PR#0 with the input hook in RAM.
- **Wrong: ESC ctrl-Q also cancels the line** (answers 1 and 3). A
  backslash at the cursor, a return, the prompt again; on row 23 the
  40-column screen scrolls and auxiliary memory does not. OpenII printed
  nothing, so its prompt was a row higher than the reference's. The lab
  describes what GETLN's own ctrl-X does, so that is how it is built:
  ESC ctrl-Q's action ends with A = ctrl-X, the firmware's wrapper hands A
  back, and RDCHAR returns it instead of reading the next key (its BRA
  became CMP, BNE: two bytes, which the pack in $F800-$FFFF took). No
  other escape code may end with that A, so the no-match exit returns the
  search index: ESC ctrl-X is consumed like any unknown key. The
  mechanism is OpenII's and marked so; the screen, cursor and holes are
  tested as measured.
- **A second unmarked assumption.** test_escape_4_8_and_quit asserted
  that the key after ESC ctrl-Q comes straight through; the conformance
  report lists it among the tests the reference fails. Like the Pascal
  edge test in the entry below, it cited nothing. Both were in the
  report's list before anyone looked: the list is worth reading test by
  test, not only as a count.
- **Measured and not matched**, and why:
  1. IN#0 with the firmware on, and the Monitor's 0 ctrl-K, set the input
     hook to $C305 (answer 4c, 4d; window.002 answer 3). Here they set the
     Monitor's. It needs a test of $04FB on the way through $FE8B, in a
     pack that has 21 bytes in pieces of at most 4, and a table entry in
     the $C400 region, which is full.
  2. PR#0 with the firmware never started (answer 4b): with $04FB poked
     to $57 the reference changes nothing; with $00 it sets $FF, $057B 0
     and $05FB the row, and leaves the window. OpenII tests bit 7 alone
     and sets the full window in both. Which bits decide is not known
     from two values, and ESC ctrl-Q with 80COL switched off does set the
     width (esc.hooked answer 4), so "leave the window in 40 columns" is
     not the rule either. Also from that answer: with $04FB $00 the
     reference's 40-column output writes $057B and $05FB; OpenII's does
     not.
  3. $04FB poked to $FF with 80 columns still on (answer 5): ESC ctrl-Q
     leaves $F7 and a backslash under the cursor without moving it, and
     the next ESC shows no '+'. OpenII consumes the key and changes
     nothing.
  4. The Monitor's own key input with 80 columns on (answer 6): a steady
     inverse space at the 80-column cell, and $057B following CH after
     ESC J or B. OpenII's Monitor cursor flashes at column 0. It needs
     room in $F800-$FFFF as well.
  None of the four is reached by typing at a prompt with the firmware on
  in the ordinary way; 1 is the nearest to a program's reach.
- **Room now:** $C800-$CFFE 5 free, $C400 0, $F800-$FFFF 21.
- **Shown to fail.** 12 tests new or changed (9 for the lab's answers, 2
  marked OpenII's own, and the old quit test cut back to what was
  measured), and two more for answer 4 that pass before and after (PR#0
  with the hooks in RAM, the Monitor's 0 ctrl-P): both fail when PR#0
  never leaves the firmware and when the input hook is never handed
  back. On the firmware of the commit before, 7 fail. Then one
  change at a time, 10 in all: ESC ctrl-Q not handing ctrl-X back, RDCHAR
  not taking it, an unknown key handed back, ESC ctrl-Q leaving $F7, the
  quits leaving both hooks or only the input hook, the alternate
  character set kept, the rows blanked, the column not kept, the old
  window during the copy. Each test fails under at least one, and each
  change fails at least one test. One of these runs stopped early: its
  search text had gone stale when the code it names changed, and the
  script refuses a pattern that does not match exactly once.
- **Harness note.** A program that polls the keyboard more than 64 times
  (a FOR loop of 30 PRINTs in 80 columns does) is taken as waiting for a
  key, so Session.type returned with the loop half run and the test of
  the bottom row first measured the wrong screen. The test now reaches
  row 23 with VTAB and checks the cursor cell before it starts.

## 2026-12-17 — leaving the 80-column firmware: PR#0, the input hook, the quits (text80.window.002, text80.quit.001 asked)

Issue 3 stays open until the 80-column firmware does what earlier tickets
had already measured. Three such points were found unimplemented, one of
them by accident.

- **PR#0 after PR#3 did nothing to the display.** Measured in
  text80.window.002 answers 1 to 3: before the statement ends the width is
  40, $04FB is $FF, 80COL is off and $36-$37 hold COUT1; the rows are cut
  at 40 columns (main memory rewritten, auxiliary left); the input hook is
  still $C305 inside the line and the Monitor's at the next prompt. Now:
  every OUTPORT asks the firmware (HCALLX $2A, XPR0), which acts for slot
  0 with bit 7 of $04FB clear, and OUTPORT then sets its hook as before.
  The test of $04FB had to go into the internal ROM, and XPR0 also hands
  back X = CSWL and keeps the slot in Y through the cut: the pack in
  $F800-$FFFF placed everything with OUTPORTX at 12 bytes (it was 7) and
  not at 14.
- **The firmware's input hands the input hook back** when it finds bit 7
  of $04FB set: $38-$39 := KEYIN, and the key in hand is still read by the
  firmware. That gives the PR#0 answers (hook $C305 inside the line, 1B FD
  at the prompt) and text80.esc.hooked.001 answer 4 ($04FB poked $FF, $F7
  or $81: $FF, $FF, $89 at the next prompt, the input hook 1B FD, the
  output hook kept), which the issue-3 entry below listed as not matched.
- **ESC ctrl-Q and ctrl-U keep the text**, through the same code as PR#0
  (QUITD falls into the change to 40 columns): OpenII cleared and homed.
  This is OpenII's choice until text80.quit.001 is answered; the measured
  cursor after ESC ctrl-Q (one row down, same column) now comes out. The
  contract's assert was written for the clearing firmware (CV $02); it is
  CV $06 now, and the description says so.
- **The Pascal write at the right edge stayed on its line.** Found while
  checking coverage: the deliberate breakage of that branch failed no test
  in the three 80-column modules, because the one test of it
  (test_end_of_line_returns_to_column_0_same_line, unmarked, no contract)
  asserted the same-line assumption and passed either way through the
  column clamp on the way in. basic.corpus.014 answer 7 gives a printable
  character at row 23, column 79 as "wrap and scroll", 34,581 cycles
  against 467 elsewhere, and the conformance report lists that test among
  those the reference fails. The write now ends in the Monitor's ADVANCE:
  column 0 of the next line, scrolling at the bottom. The scroll is
  tested as measured; where the cursor is afterwards is marked OpenII's
  own. An unmarked test with no source had stood as a compatibility claim
  since M3: when a test cites nothing, ask what it rests on.
- **Room.** $C800-$CFFE had 4 bytes free and has 9. Saved, 40: the key
  wait loops on the Monitor's KEYWAIT (9); the two quits share the reset's
  SETVID/SETKBD tail, a skipped LDA and the change to 40 columns (11); the
  two ways into 80 columns share ON80 (10); the Pascal write lost a push
  and pull that did nothing (2) and its own edge test (8). Spent, 35: the
  hand-back 13, XPR0 with the kept column 21, one INY. The $C400 region is
  full (the new table entry took its last 2 bytes); $F800-$FFFF has 23
  free in pieces of at most 4.
- **Measured and still not matched.** (1) IN#0 alone with the firmware on
  leaves $38-$39 at $C305 on the reference (window.002 answer 3); OpenII
  sets the Monitor's. The rule for when IN#0 and PR#0 take the firmware as
  on is question 4 of text80.quit.001. (2) After ESC ctrl-Q with bit 7 of
  $04FB set, the reference's $04FB has bit 3 clear ($F7, $81); OpenII's
  $FF, $89 (question 5). (3) The Monitor's input in 80 columns (question
  6), and CH while the firmware waits, as before.
- **OpenII's own, marked so in the tests:** PR#0 in the middle of a line
  keeps the cursor's column (the firmware leaves CH 0 in 80 columns, so
  the column is taken from $057B first); only slot 0 leaves, and only
  with the firmware on; the Monitor's 0 ctrl-P is PR#0; the firmware's
  cursor is steady while it waits.
- **Shown to fail.** 12 new tests (10 in test_esc80.py, 2 in
  test_text80.py; 6 marked OpenII's own). On the firmware as it was, 8 of
  the 10 fail. Then one change at a time, 17 in all: PR#0 never leaving,
  any slot leaving, leaving with the firmware off, leaving $F7, not
  keeping the column, the slot lost through the cut, the alternate
  character set kept, the cut blanking the rows or writing through the
  80-column cell store, the input hook never handed back, always handed
  back, or only its low byte, the quits leaving the hooks or setting only
  the output hook, ESC ctrl-Q leaving $F7, the cursor code not put back
  each half second, and the Pascal write staying on its line. Each of the
  12 fails under at least one, and every change fails at least one test.

## 2026-12-17 — issue #3: escape mode behind a DOS, and CHR$(18) (text80.esc.hooked.001, text80.width.002)

The report (GitHub issue 3, on v1.0.1): after PR#3, ESC shows no inverse
'+', ESC J and K do not move, ESC 4, 8 and ctrl-Q do nothing, and PRINT
CHR$(18) clears the screen.

- **Not reproduced at a bare prompt, reproduced with the hooks in RAM.**
  ESCKEY asked whether the input hook was $C305. With $36-$39 pointing at
  jumps to $C307 and $C305 in page 3, every symptom appeared. A DOS does the
  same: the lab read the hooks under DOS 3.3 and two BASIC.SYSTEMs, and they
  hold the DOS's addresses whenever a program looks (answer 5).
- **The rule, from the lab's cases.** The hooks decide nothing (answers 2,
  3). With the input hook at the Monitor's own, $04FB reads $01 and escape
  mode is the Monitor's; with $04FB poked $FF the '+' still shows and only
  4, 8 and ctrl-Q stop (answer 4). OpenII's reading: the firmware's escape
  mode runs when bit 3 of $04FB is set, which its key input sets and its
  output clears; its own three keys need bit 7 clear. That is an inference
  from eleven cases, not a statement of the lab's. OpenII adds one
  condition: with bit 7 set the 80-column display must be on, so 40 columns
  after reset ($04FB $FF) stays the Monitor's, as monitor.rdchar.entry.001
  measured it with keys through the hook.
- **The key wait no longer restores $04FB.** It sets bit 3 and leaves it;
  $F7 becomes $FF at the next key, as the lab saw.
- **Room.** The $C800 region had 3 bytes free. The Monitor's escape table
  and search (58 bytes in the same region) are now the firmware's: one
  table, ordered so that the firmware's own five codes come first, A to D
  sit at a multiple of four and the arrows come last; the Monitor's entry
  starts its search below the arrows and passes Y = $FF, which the five
  refuse. The upper-casing moved there too, which let ESCKEY fit its gap in
  $F800-$FFFF.
- **Back to 80 columns keeps the text** (width.002 answers 1 to 5): ctrl-R
  and ESC 8 lay each row's 40 characters into columns 0 to 39, blank the
  rest, set the full window and keep the cursor; in 80 columns already they
  do nothing. Activation (PR#3) still clears. To 40 columns the column is
  now kept (ESC 4 at the prompt: CH 1; PRINT "XYZ";CHR$(17);: CH 3), and
  the copy runs with the full window set first.
- **$04FB after ESC ctrl-D is $29** (answer 6): the controls-off bit moved
  from bit 1 to bit 5.
- **Measured and not matched.** (1) After ESC ctrl-Q the reference's cursor
  is one row down in the same column (CV 4, CH 1 from CV 3); OpenII clears
  and homes, and what the reference's screen holds then was not asked. (2)
  The reference's input sets the input hook to the Monitor's when it finds
  bit 7 of $04FB set (answer 4, and text80.window.002 answers 1 to 3), so
  there $04FB reads $F7 or $81 after ESC ctrl-Q where OpenII's reads $FF or
  $89. (3) With the input hook at the Monitor's and 80 columns on, ESC J
  from CH 0 leaves $057B $4F on the reference and 1 here; and the cell the
  lab calls "under the cursor" holds $20 there, where OpenII's Monitor
  cursor sits at CH. (4) While the firmware waits for a key the reference's
  CH reads 0 and OpenII's the column; no program can see that without an
  interrupt.
- **Shown to fail.** `tests/firmware/test_esc80.py` has 30 tests (6 marked
  as OpenII's own). On the firmware as it was, 15 fail. The other 15 test
  what did not change or what is new in the mechanism, so each was shown
  under one change at a time, 19 in all: no bit-7 guard, the Monitor's
  entry passing Y $00 or searching the arrows, ESCKEY without its
  80-column test or without bit 3, a key wait that does not set bit 3, the
  copy back to 80 without the blanking, without the already-80 test, with
  the old window, or homing the column, ctrl-R or ESC 8 clearing as
  before, the change to 40 always or never going to column 0 or copying
  with the old window, controls-off in bit 1 or stopping every control,
  the arrows' moves one entry off, and TAB as an escape code. Every one
  of the 30 fails under at least one.
- **For review.** text80.width.001 answer 2 (the column becomes 0 after a
  change to 40 columns by a direct call) and width.002's note (the column
  is kept through PRINT) may be one fact seen from column 0; the lab
  flagged it.

## 2026-12-17 — the firmware tests and contracts as a conformance suite

The aim: a new work can be judged by this repository's checks without
`src/`. The audit first, on 803bded (727 firmware tests, 199 contracts).

- **Names.** With the harness given only the 256 ABI names, 691 tests ran
  unchanged and 36 did not: 15 called the Pascal 1.1 entries by OpenII's
  labels, 8 the scroll by a label where the ABI has MON_FC70, 5 hooked the
  cassette routines, 4 took the interrupt handler's label, 2 used the
  build's record of unused bytes, 2 a label's place. The contracts needed
  nothing: every called entry is an ABI name or four hex digits.
- **A trap in the old lookup.** A name the symbol table lacked was read as
  hex, so on another image `FADD`, `FADD1` to `FADD5`, `FADDA`, `FADDC` and
  `DEF` would have been addresses. Names are now ABI entries or refused.
- **What changed.** Thirty-two of the 36 use public routes (the Pascal
  offsets at $C30D-$C310 as Pascal reads them, $FFFE, the cassette's soft
  switches, MON_FC70); 14 tests are marked `@openii_only` with a reason
  (the banner's text, the signature's characters, the report of an
  unsupported entry, the build's stubs, fill and layout, and four
  behaviours the reference does not share or is not known to).
  `tools/conformance.py` runs the other 717 with the 199 contracts: 916
  checks, 36 s at 8 jobs, in the gate.
- **Shown to fail** on images made from OpenII's own: COUT1 returning at
  once, 607 of 916; $D000-$F7FF zeroed, 282; an empty image, 0 (two tests
  passed on it at first: they never read the image, and are now marked); a
  reset vector into a jump to itself, 0 in 196 s. The first runs counted 891
  to 897 checks on the broken images, because a failed class fixture drops
  its tests; each now fails with the fixture's error.
- **What the audit did not settle.** 207 tests cite no contract or document
  in their text (347 more only through their class), and 87 of the 199
  contracts are cited by no firmware test, so their prose answers (about
  48,000 words) are checked only by the one observed case each carries. An
  unmarked test is OpenII's reading of a document until it has run on the
  reference, which is the lab's to do and has not been asked.

## 2026-12-16 — the 80-column blank follows INVFLG's bit 7 (text80.clear.inverse.002)

The lab's survey of 7c6894d found UCSD Pascal 1.2_3 and Profile1 with their
80-column screens full of '@'. The cause came in with
text80.clear.inverse.001's change (0a37f6a), after 1.0.2. The clears wrote
$A0 AND INVFLG, which fits the three values measured ($FF, $3F, $7F) but
gives $00 under INVFLG $00. Both disks call the Pascal 1.1 init with
INVFLG $00. Our init then cleared before PWRITE set INVFLG to $FF.

- A rule fitted to three measurements is a guess about the rest. The
  ticket measured five more values: the blank is $A0 when bit 7 is set and
  $20 when it is clear. ORA #$20 after the mask gives that in both places
  the blank is built (CLEOWC's run and CLEOLZ's 80-column branch).
- The reference's init sets INVFLG to $FF before it clears. PINIT80 now
  sets bit 7 with TSB INVFLG (A already holds $91), and PWRITE80 still
  makes it $FF.
- Pack 0 had the 2 bytes but not in one piece. MONJMP (a JMP (abs,X))
  became a 3-byte unit of its own, which a small gap takes.
- The simulator did not show the bug until the call matched the title's
  state: the init entered with the INVFLG the title had. Setting INVFLG
  after the init, as the first check did, hid it.

## 2026-12-16 — the hi-res four, and room in BASIC's pack (basic.corpus.035, part 2)

$F48A (right), $F49C (XDRAW's dot, then a move), $F4B3 (DRAW's dot, then a
move) and $F4D5 (up) are fixed slots. With $F504 (down, basic.corpus.025),
they become one unit, HMOVES, pinned over $F461-$F532. An ERR checks each
entry's offset, and the spare bytes between the slots hold HSTEPY and the
left/right dispatch. The line and shape code now step through these moves
on the address (HSTEPX, HSTEPY), so a line no longer recomputes the
position for every dot.

- One flag needed its own code. The contract gives $F4D5's C as set,
  including on BasicBuildingBlocks1's call, while $F504's measured flags
  vary (C clear in most cases). HUP's two group-change paths therefore end
  through HUPC (SEC) rather than the shared HDNHI.
- Room: the unit needed about 12 bytes more than pack 1 had free, but a
  feasible packing needed about 30 more. The 1-2 byte gaps between pinned
  entries are dead space, and a 3-byte gap needs a 3-byte unit. So slack is
  not enough. The work went two ways:
  - Small units that cost nothing to split: FP constants and message
    strings referenced only by full address (PI2, TWOPI, FR4, the NZ
    constants, " IN ", "BREAK"), and the units before STRLIT and VAL.
    RMULZC and RADDZC overlap RND's first byte, and OPTAB, ERRTAB and
    FOUTBL are indexed, so those stay whole.
  - Real savings:
    - $DB5A's load is OUTQST.
    - LINFND (JSR LINGET) falls into FNDLIN, using the free bytes in front
      of it.
    - ARYNXT and LOWNXT share the array and line link steps.
    - POP raises RETURN's RG error.
    - COLDST's FRETOP and TEMPPT stores are already done by SCRTCH.
    - NEGFCH complements the mantissa in a loop.
    - $FEB9 goes through IOREST; XSPC3 serves five places in the Monitor
      code.
    - HPENXY moved to pack 0 and HCOLADJ to $C400 (HCALLX $28).
- Speed is part of the interface. A shared JSR in FRETMP (INDLNK) made
  string comparison 20 cycles slower than the reference's measured bound
  (TestCorpus022), so it was withdrawn. NEGFCH's loop costs about 30
  cycles per negation (FADD sign changes, INT of a negative number), and
  ARYNXT costs 12 per array skipped in a search. No contract bounds these
  yet; they are candidates for the lab's timing comparison.
- Mutations: each hi-res test, and the NEGFCH, LOWNXT and ARYNXT rewrites,
  were shown to fail under a one-instruction change of the same size.

## 2026-12-16 — unlisted addresses placed on purpose (basic.corpus.035, part 1)

basic.corpus.034 listed 15 more addresses that dev titles enter but no
contract had named; 035 measured their interfaces. Seven were already
placed and tested from basic.corpus.027 ($FE98, $FE9E, $FEA1, $F3D9,
$F3DB, $F3DE, $F830). Of the other eight, three were already right, but
only because of how the units happened to fall ($D39A, $D539, $DEBB); four
were wrong ($EBAF ran an RTS, $E82E negated first, $FBF4 hit an undefined
opcode, $FC68 was the middle of a JMP). The hi-res four ($F48A, $F49C,
$F4B3, $F4D5) are still to do.

- Jump entries whose target already lands on the address cost nothing:
  pin_units "covers" them. They turn luck into a build check.
- Fixed addresses also show where the reference's routine boundaries are,
  and room is sometimes made by honouring them. ADVANCE from $FBF4 is
  exactly nine bytes, so its RTS is $FBFC (measured: returns at once) and
  STOADV follows on $FBFD. One unit pinned across $FBF0-$FC0F replaced
  three fixed fragments (a JMP, an inline RTS and a JMP) and made pack 0
  feasible again.
- The measuring pass assembles units at $1000, so a unit cannot branch to
  a fixed label outside itself. The ADVANCE unit starts four bytes early
  with its own JMP NEWLINE.
- A lab sentence like "X, Y and V come back unchanged" can be true only
  of the cases it tried. LF's scroll case (Lf002, measured) returns Y $28,
  and $FC68 is the same code after the INC, so the scroll case keeps
  SCROLL's Y. The test suite caught the change that would have broken it.
- $F830's byte is VLINE's branch offset (ADC #$60 into CLRSCR), so there is
  no room to also clear $07F8, as the reference does. KUNGFU does not
  depend on it (answer 6), and the difference is recorded in lores.s.
- Mutations: each new entry's test was shown to fail. Two initial
  mutations proved nothing: one did not assemble, and one (ADVANCE
  comparing with WNDBTM) needed a test with CH between $18 and the width.

## 2026-12-16 — $FB93 for Zaxxon 128K, the measured part (basic.corpus.034)

The lab's survey of 1.0.2 found ZAXXON_128K_hr (dev by tools/corpus.py's
rule: the title is the file name without its extension; the owner had it
as held-out) stopping at a BRK when it calls $FB93. On OpenII's images
$FB93 was inside the escape-key code in 1.0.1, where the call happened to
return harmlessly, and on a $00 operand byte in 1.0.2. basic.corpus.034
answer 1: $FB93 returns with X, Y and S kept, C set and V clear, D and I
kept, and touches nothing else. Its A (with N and Z) is a function of A, X
and D, but the lab withheld those values because they would show the
routine's constants. Answer 4: the title ignores the result.

The owner ruled (2026-12-16) to implement the measured part and flag it:
MON_FB93 in abi/entries.json with `verify: true` and a PARTIAL note, and
FB93RET (`SEC / CLV / RTS`) pinned on it. A, N and Z stay as they came in,
so A differs from the reference except where it is ignored.

Pinning 3 bytes at $FB93 split a 59-byte gap. The exact solver showed pack
0 infeasible by one byte (35 bytes of slack, lost in small fixed gaps), and
no unit merged before or after FB93RET helped. Any unit 1 byte smaller
packs. The byte came from code written earlier the same day: CLEOLZ's
80-column branch now sits just before CLRLEND and falls into it, which
saves its BEQ (-2). The 40-column loop's BNE became a BRA, with the same
cycles; Y cannot wrap there because the CPY ends the loop first.
KEYWAIT's `SEC / RTS` tail could have been shared too, but only by
reordering its polling loop, which would change the cursor blink.

Tests (test_corpus_entries TestCorpus034): the title's own call (X, Y kept,
C set, V clear, nothing written outside the stack and the call's
trampoline), plus four register sets. SEC to CLC, CLV to NOP and RTS to
BRK each fail them.

basic.corpus.034 answer 3 also maps every unlisted address the survey's
working images enter (17). The interfaces of 15 of them are asked for in
basic.corpus.035, so that each can be placed on purpose.

## 2026-12-16 — 80-column clears use INVFLG's blank (text80.clear.inverse.001)

The lab's answers: in 80 columns every clear writes $A0 masked by INVFLG,
in both banks. That is $20 under INVERSE ($3F) and under FLASH ($7F),
since there is no flashing blank, and $A0 under NORMAL. It covers $FC9C,
$FC42, HOME, Ctrl-], Ctrl-K, Ctrl-L, a scrolling line feed and GETLN's
Return. 40 columns always use $A0, and Ctrl-] Ctrl-K Ctrl-L do nothing
there. $FC9C in 80 columns returns Y $28, not the window's width, with P
$37, as in 40 columns.

OpenII cleared with $A0 in every case, and CLEOWC returned Y = WNDWDTH
($50). All eight cases go through CLEOLZ, then CLEOWC (internal ROM), so
there is one fix: CLEOWC's blank is `LDA #$A0 / AND INVFLG`, and Y is left
where the even run ends ($28 for the full window), without the
`LDY WNDWDTH` (cx: net 0 bytes). CLEOLZ's 80-column branch can no longer
fall into the 40-column loop, which relied on Y = WNDWDTH to skip it, and
HCALLX gives back neither A nor the flags. So the branch makes the blank
itself, then `BIT #$40` (no blank has bit 6) sets Z for $FC9C's P $37, and
it ends at CLRLEND (pack 0: +8 bytes, 38 free).

Tests (test_text80 TestClearBlank80): the eight cases under INVERSE, FLASH
and NORMAL, in both banks; $FC9C's A, X, Y and flags; GETLN's Y $28; and 40
columns staying $A0. Every INVERSE and FLASH case and each Y check fails on
the old code (19 failures).

Still open: GETLN's P in 80 columns. The reference gives $B4 (N set) and
OpenII $34. Answer 4 shows N does not come from $FC9C, and no measured
rule explains it.

## 2026-12-16 — issue #1: the right arrow keeps the screen's byte (monitor.getln.pick.001)

The lab measured the right arrow's echo. With real keys the reference
stores the screen byte under the cursor as it is, bit 7 included, and
echoes that byte. A normal cell stays normal, inverse stays inverse and
flashing stays flashing, and after INVERSE a normal one prints inverse.
80 columns is the same, and the issue's BASIC edit leaves line 10
unchanged. monitor.fd75.getln.001 answer 4's "bit 7 clear" (12-10) was
measured with the lab's own key routine, and the reference gives that only
there: the lab found the routine's returned Y decides which cell is picked.
OpenII had built that artefact in: GLPICK converted the cell with SCR2ASC
and cleared bit 7, so COUT1 printed normal letters as flashing.

GLPICK now stores LOADCELL's byte unchanged. SCR2ASC had no other caller,
so it went too: pack 0 has 46 bytes free. Pack 0 was re-laid around its
pinned entries (38 symbols moved). None of the fourteen unlisted timed
addresses (basic.corpus.033 answer 2) is in $F800-$FFFF. Keeping SCR2ASC as
dead code moved 44 symbols, so it was no help.

Tests: the contract's assert is now the reference's real-key result. The
picks in the escape-mode tests have bit 7 set. New cases: normal, inverse
and flashing cells, INVERSE, 80 columns (test_text80) and the issue's BASIC
edit (test_basic TestEditListedLine). Every new case fails on the old code
except flashing cells, where old and new agree.

Seen while testing, left open (both were there before; neither is part of
issue #1):
- in 80 columns GETLN returns Y $50, where monitor.getln.edit.001 answer
  3(d) measured $28 (P $B4);
- in 80 columns after INVERSE, Return clears the rest of the row to $A0,
  where the reference clears it to $20 (monitor.getln.pick.001 answer 5).

## 2026-12-16 — issue #1: escape moves broke line editing (RDCHAR changed X)

A user reported (GitHub issue #1) that editing a listed BASIC line with
ESC I or ESC D and the right arrow went wrong: a beep and garbled output,
a ?SYNTAX ERROR on Return, and backspace going past the start. The cause
was RDCHAR's escape path. ESCKEY's table search (XESCAPE, moncx.s,
since M5) returned with X set to the key's index in its table: 3 after
ESC D, and $FF after the key that ends ESC I/J/K/M mode. GETLN keeps its
buffer index in X. After ESC D, input was stored from index 3, behind
leftover bytes. After ESC I ... space, X was $FF, which GETLN treats as the
256th character, so it rang the bell, printed `\` and cancelled the line.

The fix is a PHX/PLX around ESCKEY in RDCHAR (2 bytes, pack 0: 30
free). monitor.getln.edit.001 answer 2 had measured this: ESC K Return
Ctrl-U Ctrl-U Return stores from index 0. But the contract's assert used
another key sequence, and monitor.rdchar.entry.001's only run used
'Q', with no escape at all. Lesson: a measured answer that no assert or
test checks is not covered. The new tests in test_monitor take that answer
as written, plus once-only moves and moves that stay in escape mode, and
check that RDCHAR keeps X. All 8 cases fail without the fix.

Still open from the issue: a character taken with the right arrow is
echoed as it is stored, with bit 7 clear, so COUT1 shows it inverse or
flashing. monitor.fd75.getln.001 answer 4 says only "echoes 'FX'", which
gives neither the byte sent to the hook nor the screen cell. That is a lab
question.

## 2026-12-15 — $FABA: a card that cannot boot sends the scan on (reset.slotboot.003)

The lab's answers: the CFFA2 and SCSI cards, with no media, both jump to
$FABA, and the reference then goes on to slot 6. The CFFA2 also calls
$FCA8 (WAIT) as a delay, which OpenII already lists. $FABA reads only
$00-$01: it tests the pages below $01 down to $C1 ($00 as it stands), keeps
X, and changes only $01 and $07F8. With no slot left it goes to BASIC's
cold start without the banner. Nothing is pushed for a return, and the two
bytes above S on entry to a slot are only leftover power-on RAM.

SLOTBOOT is now `LDX #0 / STZ $00 / LDA #$C8 / STA $01`, falling into
SCANNXT, which is placed on $FABA. SCANNXT has the old scan loop, plus a
`JMP BASIC_COLD` when no slot is left (2 bytes more in all). COLD's own
`JMP BASIC_COLD` after `JSR SLOTBOOT` is never reached, but stays because
the JSR keeps the measured S $FD at the slot and a unit must end with a
transfer.

Tests: TestSlotScanGoesOn has a card that gives up in slot 7, answer 3's
$01 cases from a direct call, and the no-slot cold start: the screen kept,
the program gone, and no read of page $C0, since slot 1 is the last page
tested. Six same-size mutations were each caught. One, `CMP #$C0`, changed
nothing visible until the test checked I/O reads. In MAME, slot 6 boots
with cffa2 or hsscsi (no media) in slot 7. Pack 0: 32 free.

## 2026-12-15 — after 1.0: a slot 7 card with no media stops the scan (reset.slotboot.003)

A user reported, through the owner, that under an emulator a disk in slot 6
does not boot. The screen fills with $00 cells and the Monitor prompt
appears, while 6 ctrl-P boots it. OpenII's own MAME runs reproduce it with
MAME's cffa2 (no CF image) or hsscsi (no drives) in slot 7: $C700 is
entered, control reaches RAM ($00FA or $0FC8) and a BRK stops it, and slot
6 is never tried. A Disk II in slot 7, with slot 6 empty, boots normally.
The card's ROM hands control back to the system ROM in a way OpenII does
not serve. reset.slotboot.001 measured only a card that boots, so
reset.slotboot.003 asks how such a card comes back, and what the reference
does then.

## 2026-12-15 — 1.0: the banner is "OPENII ROM 1.0"

The owner named this build 1.0, and the banner now reads "OPENII ROM 1.0".
At 14 characters it is centred exactly (columns 13-26), one byte shorter
than "OPENII COMPUTER", which was the banner for one commit (b03d555).
tools/corpus.py recognises both. The owner will run a full regression
check for the banner change.

## 2026-12-15 — $FB51 for Chess; the banner is "OPENII COMPUTER"

- $FB51 (basic.corpus.033 answer 1) is FULLWB, a 6-byte stub
  (`PHP / LDA #40 / JMP SETWW`) into SETWND's tail. That tail already gives
  bottom 24, row 23 through TABV, Y = BASH and PLPZ's flags. FULLWB
  differs from SETWND only in leaving WNDTOP and WNDLFT, and in a width of
  40 whatever the display. COLDVEC moved after it to fill $FB57-$FB5A, up
  to TABV.
- Pack 0 was then one byte short. An exact solver (gaps smallest first,
  waste capped at the slack: seconds for pack 0) showed it could not fit,
  and that saving any one byte, or splitting any unit, would make it fit.
  No free cut or one-byte saving was left in pack 0. ZFAC0 moved to
  math.s, where it sits on its own entry $F000 instead of behind a JMP:
  8 bytes freed in pack 0 for 5 in pack 1. Pack 1 then needed a free cut
  (VTABS) to pack. Room now: pack 0 36 free, pack 1 61.
- The owner asked for the banner to read "OPENII COMPUTER", or "OPENII" if
  room was short. It is the same length as "OPENII ROM - M4" (15), so it
  costs nothing, and XBANNER centres it at columns 12-26 for both the boot
  and $FB60. tools/corpus.py recognises both banners (journals hold the
  old one). The banner-only check, `startswith`, had never matched the
  centred banner (it starts with 12 spaces), so such boots were counted
  as RUNNING. It now strips the leading spaces.
- In MAME, Chess (dev, 7e2e3774d143) is in hi-res mode at 5, 20 and 30 s,
  where it used to stop at the banner. Five same-size mutations were each
  caught.

## 2026-12-15 — Chess's $FB51: timed is not listed (basic.corpus.033)

The lab's report (a map, from the owner) on How About A Nice Game of Chess
(dev, 7e2e3774d1438561) says its boot call to $FB51 returned on the 16:16
build and does not return on the 18:22 one. $FB51 was never an entry:
basic.corpus.027 left it out as "covered" by basic.timing.entries.001, which
gives cycles only. It now falls one byte inside SCR2ASC, a packed routine.
The pack 0 shifts from neon's totals and from 032 moved what runs there,
and any layout change could have done the same.

Lesson: an address counts as covered only when a contract gives its
interface. basic.timing.entries.001 times fourteen more unlisted addresses,
so basic.corpus.033 asks for $FB51's interface, and asks whether any title
enters those fourteen from RAM.

## 2026-12-15 — TheCorrespondent's eight entries (basic.corpus.032)

The lab's answers gave all eight interfaces, and each is now a listed entry:

- $E74F is COMBYT's `JMP GETBYT`. With GETNUM and COMBYT in a unit of
  their own, pinned at $E746, it costs no bytes, and it is GETBYT three
  cycles later, as measured. GETADR ($E752) became a unit of its own: since
  $E764 (PEEK) was listed, its body could not sit under $E752.
- $DA63 (QINTGR), $DEB2 (PARCHK) and $DAD2 (CRDO, by a JMP) are existing
  routines. ISLETC ($E07D) became a unit of its own, so that it sits on its
  entry instead of behind a JMP.
- $E6DC is LEN1's FREFAC half: `LEN1 JSR CHKSTR` now falls into
  `LENFAC JSR FREFAC`, at the same cost.
- $EB9D floats $9E-$9F as a positive number. FLOATS now takes A = FACHO (its
  two callers both have it in A) and skips FLTPOS's `SEC` with a BIT #
  byte, so the routine is the same size.
- $FFA7 is GETHEX, a 10-byte wrapper around the Monitor's own hex reader in
  the internal ROM. MGETNUM0 sets A2 to $0000 first, because the interface
  always writes A2, while the Monitor's MGETNUM keeps A2 when there is no
  number. The wrapper then turns MGETNUM's carry into X = 0 or 1 and steps
  Y past the stopping character. Lower case was not measured; OpenII
  accepts a-f, as its Monitor does.

Packing lessons:
- Pack 1 first failed with 48 bytes slack: a 16-byte unit had a largest gap
  of 15. The COMBYT arrangement gained 6 bytes and it packed (63 free now,
  up from 57).
- Pack 0 failed twice by one byte, with 29 and 34 slack, and a search 30
  times larger did not help. What worked was filling the 25 bytes before
  $FFA7 with HCALLX (17) and MONLINE (8) instead of a spare byte, then
  splitting CMD_GO's 17 bytes into 11 and 6 (GOCALL, reached only by JSR).
  Free cuts in units of a size that keeps missing help more than search
  budget. Pack 0 has 34 free, c3 and cx 2 each.

In MAME, TheCorrespondent (dev, 26e199efc2fed199) reaches its editor by
60 s, with no unsupported-entry stop. The tests are TestCorpus032 in
test_corpus_entries, and eleven same-size mutations were each caught (one
needed a "77)" case added). The stack-balance test skips $DEB2 and $E74F,
which evaluate through CHRGET; TestCorpus032 checks their S.

## 2026-12-15 — TheCorrespondent to dev; snapshot cracks are not fixed

From the owner, the lab's report on TheCorrespondent and Word Attack! (a
map). Both are held-out titles.

- TheCorrespondent matched on the 12-14 build and now stops at $E74F, a
  3-byte gap between $E74C and $E752 since the BASIC entries of this week.
  It also enters seven more unlisted addresses that OpenII's code happens
  to serve. The owner moved it to dev; basic.corpus.032 asks for all
  eight interfaces, so that they are fixed before a layout change moves
  them.
- The owner's ruling, the same day: snapshot-based cracks, disks made by
  dumping a running machine (an F8 ROM reset dump, a Wildcard-style NMI
  dump) that restore memory and a saved stack and resume in the middle of
  the reference's routines, will not be fixed. Matching the stack frames
  they set up is not realistic, and software-preservation archives very
  likely hold clean copies from disk flux. Word Attack! (it resumes at
  three points inside the reference's BASIC) stays held-out under this
  ruling, and so does Visible Computer, which until now was waiting for
  BASIC to be compacted (2026-12-13, below). This is not a feature drop:
  the firmware loses nothing.
- TheCorrespondent is probably a Wildcard dump too, but it fails by
  calling an unlisted entry, not by resuming mid-routine, so the owner
  let basic.corpus.032 go ahead: the title may still be fixed from its
  answers.

## 2026-12-15 — neon's totals, set last

The owner's ruling: neon's two totals of $F800-$FFFF (sum modulo 256 and
exclusive-or) are abstract totals, like a one-way hash, not ROM bytes; find
them on OpenII's own image and set them as the build's last step.

- `tools/totalsweep.py` asks neon, with the RAM signs of basic.corpus.026
  answer 2 ($54 non-zero: the sum is right; $5D zero: both are). The sum:
  256 variants with three spare bytes set per variant, one sum accepted
  ($3E). The exclusive-or with that sum: the 128 values whose low bit
  agrees with the sum's (a sum and an exclusive-or of the same bytes
  always agree there), two accepted ($36 and $96, neon knowing more than
  one Monitor ROM). About a minute and a half each, eight runs at once.
- The build sets $FB3F, $FC65 and $FF39 last: 1-byte gaps between fixed
  entries that no unit fits, so no room is lost. They are `totals`
  entries ($00 while the image is checked against the listing, then set),
  with the owner's approval; apply_totals refuses entries that disagree,
  a count other than three, a byte already used, and totals out of reach.
- On the built image neon shows the reference's signs: hi-res page 2
  steady at 20, 30 and 40 s, $54 non-zero, $5D zero. neon is off the
  known-incompatibilities list.

## 2026-12-15 — modem_util: an empty last statement under BASIC.SYSTEM (basic.corpus.028)

Under BASIC.SYSTEM every statement starts at $D820 (basic.trace.002). For
a line ending in ':' it enters there with Z set, as CHRGET leaves it on the
line's end byte; OpenII's DOSSTM took Z set as ?SYNTAX ERROR (true of the
one case measured, a keyword at TXTPTR, basic.dos.002 answer 3). Shown on
OpenII itself: with Z set going on as NEWSTT does from TXTPTR, which still
gives ?SYNTAX ERROR for a keyword, modem_util runs past line 30 into its
file browser (with Z clear and A $00 it would still have failed, so Z is
set). basic.dos.007 then measured it: on the reference Z set goes on from
TXTPTR (a ':' or a line's end byte) and Z clear there is ?SYNTAX ERROR;
BASIC.SYSTEM enters with A $00, P $37 on the line's end byte.

The two keys lost after the error (028's description) were not looked at:
the error no longer happens there.

## 2026-12-15 — Oregon Trail's $F6B9 and $E306 (basic.corpus.031)

- $E306 is ERRDIR. It was at $E305, in the unit pinned for GIVAYF ($E2F2),
  so one spare byte after SNGFLT puts it on $E306 itself: no JMP.
- $F6B9 is HGETXY, HPLOT's and DRAW AT's "x,y" reader, now returning as
  the lab measured: X/Y = x, A = y, N Z from A, C clear. HMOVE and HLINTO
  store y from A instead of X. A wrapper (HFNS) and a JMP left pack 1
  unable to pack even with a 30x search; with HGETXY's unit pinned on the
  entry and its range check counting x's high byte down in Y (DEY ... INY,
  the size of the old CMP #1), so Y needs no reload, it packs.
- CSTVEC (data, after a JMP) is a unit of its own: a 6-byte piece for a
  6-byte gap.
- The ten gaps of 1-3 bytes between fixed entries in pack 1 hold 22 bytes
  that only one unit is small enough to use, so pack 1's real slack is
  about 22 bytes less than p1diag's figure (44 here, and it did not pack).

Pack 1: 57 bytes free (61 before).

## 2026-12-15 — softporn's four BASIC entries (basic.corpus.030)

Each interface the lab measured is a routine OpenII's port already has:
$E108 POSIN2 (sign check, then AYINT), $DB41 STRPRT's loop from its
LDY #0 (STRPRX), $E764 PEEK, $EB21 MOV1F. As four JMPs they cost pack 1
24 bytes of slack and it no longer packed. Pinned instead:

- $E764 and $EB21: their units sit on the entries (no JMP).
- $DB3A/$DB41: STROUT, STRPRT and OUTQST are a unit of their own, so it
  sits at $DB3A and STRPRX falls on $DB41. To split it off: the PRINT
  code before ends BRA XSPAC2 (OUTSPC returns Z clear, so the BNE was
  always taken); TABER's branch to SNERR4, now in another unit, goes to
  its own SNERRP; STRPRT's loop is DEX/BEQ STRPRR ... BRA STRPR2, as Y is
  at most 255 there (X runs out first), so the JMP OUTSPC after the old
  BNE could not run. A unit cannot branch to a fixed label: pass 1
  measures units at a dummy address.
- $E105/$E108/$E10C: INTEVL is JSR FRMNUM (FRMEVL, then CHKNUM, as
  POSINT did), so POSIN2 falls on $E108 and AYINT on $E10C, and the unit
  (cut off from the array code after QINTGO) sits at $E102: three JMPs
  and two holes gone. NONONO is a JMP FCERR now (out of a branch's reach).
- Whether $E108 checks VALTYP was not measured; POSIN2 does not.

Pack 1: 61 bytes free (71 before).

## 2026-12-15 — $C2 at $FB12 for SuperBase ][ (basic.corpus.029); INIT and TABV inline

The revised basic.corpus.029 showed that $C2 at $FB12 is enough: OpenII
with it forced matched the reference at 20 and 40 s. It is a data entry,
BYTE_FB12, approved by the owner's decision of 2026-12-14.

The fixed byte cut the 13-byte gap at $FB11 that A2TOA1 filled exactly,
and pack 0 no longer packed (no fit at slack 44, nor at 45 or 48 with
units merged: merging costs more in flexibility than it saves). What
worked was removing JMPs and holes at fixed entries:

- INIT ($FB2F) is inline: STZ SAVEP, then a BRA into $FB33's JMP INITLR
  ($FB32 was a hole; INIT_I's two bytes left the packed unit).
- TABV ($FB5B) is inline: STA CV, JMP VTAB_I, filling the five bytes
  before $FB60 ($FB5E-$FB5F were a hole). Its callers use TABV.
- XCRXD is LDA #CR, JSR XCOUT, falling into XPRXD (CROUT is LDA #CR,
  JMP COUT), 3 bytes less.

Pack 0 now has 48 bytes free (45 before $FB12). CR at $FC62 could be
inline the same way but saves nothing: NEWLINE is also a branch target
in its unit.

## 2026-12-15 — monitor.carry.001: INIT, HOME, SETVID, SETKBD keep the carry; $FE98

CarmenWorld2 calls INIT, HOME, SETNORM, SETVID and $FE98 with carry set,
and $FE98 needs it: with carry set it sets the hook X names to $00, A OR
$C0 (as $FEA1), with carry clear it prints in the form of the Verify
command. OpenII cleared C in four of the five, so $FE98 went the wrong
way.

- SETWND (INIT's and SETTXT's tail), HOME and CLREOP push P on entry and
  leave through PLPZ: PLP, then BIT of a $00 byte, which sets Z and
  clears N and V but leaves C, D and I as the caller had them.
- KEYIN and COUT1 are both on page $FD, so SETKBD/$FE8B and
  SETVID/OUTPORT now share one way: X and Y, then OUTPA (A to $3E) and
  OUTPZ (ORA #0, not CMP, which set C) into $FE9E's test. SETKBD_I's
  11-byte unit is gone, and $FE8B with a slot now stores A in $3E as
  basic.corpus.001 answer 3 says.
- $FE98 is BCS OUTPN; with carry clear it stops at the BRK at $FE9A
  (reported as $FE9A). OUTPORT jumps over it to OUTPORTX, a 7-byte unit.
- Packing: slack 45 with no exact fit until three free splits after an
  RTS (COLDVEC, 4 bytes; SLOTSIG, 5; CLREOLX, 5) gave the small gaps
  units to take. A HOME wrapper pinned at $FC58 cost the 7-byte gap
  after the JMP there, more than pushing P in HOME itself.

## 2026-12-15 — basic.corpus.031 (Oregon Trail's disk 1); OTR-S1 moved by mistake, then back

**Correction, same day.** I took the report's "Oregon Trail (disk 1)" to
be OpenII's OTR-S1 images and moved them to dev with the owner's yes. The
answer's notes show the lab measured "Oregon Trail (Disk 1 of 2).dsk"
(sha256 fafecf6c...), which OpenII's manifest does not have. Its title,
"Oregon Trail", is a development title by our rule, and the OTR-S1 images
cannot be run (runnable: false). So OTR-S1 went back to held-out, and the
contract names the lab's image. Lesson: match a report's disk by hash or
file name, not by a title that resembles it, before asking the owner to
move anything.

The original entry: The report: under an active
ONERR, after the title's call to $F6B9 in line 1005, OpenII's program
ends at the prompt; the reference goes on to line 1010 and calls $E306.
Neither is listed in OpenII. The contract asks for both as interfaces,
$F6B9 with and without ONERR active and where BASIC goes on, and any
other unlisted address the title enters in its first 60 s.

## 2026-12-15 — softporn to dev; basic.corpus.030

The owner moved softporn (held out) to dev on 2026-12-15, the sixth such
ruling. The report: OpenII stops at its own "UNSUPPORTED ROM ENTRY $E108";
the reference also enters $DB41, $E764 and $EB21. None of the four is
listed in OpenII ($E108 is fill three bytes after the entry $E105). The
contract asks for all four as interfaces, plus any other unlisted address
the title enters in its first 60 s, so that one contract covers the title.

## 2026-12-15 — basic.corpus.029: SuperBase ][ and the byte at $FB12

The report says SuperBase ][ stays in 40 columns on OpenII because it
needs the reference's byte at $FB12. The owner decided on 2026-12-14 that
the byte may cross by ticket once there is a contract. In OpenII $FB12 is
not fixed: it is the operand byte ($3E) of A2TOA1, which the packer put at
$FB11, after the signature at $FB09-$FB10. The contract asks for the
accepted value and the property the title tests, how and when it reads
it, and whether forcing that value on OpenII is enough. If it is, the byte
becomes a data entry at $FB12.

## 2026-12-15 — modem_util: the prefix idiom works on OpenII; basic.corpus.028

The report puts modem_util's first failure in BASIC.SYSTEM's handling of
line 30, ProDOS's idiom for reading the prefix. Typed tests on OpenII,
under the title's own ProDOS, with lines of our own (no LIST of its
program):
- `PREFIX` at the prompt prints /SHRINT.BINSCII/;
- PREFIX then INPUT reads it (16 characters), and the title's own P$
  holds the same after its error;
- setting the prefix from a literal (with or without a space) or from a
  variable works;
- the report's form of line 30, entered as line 1000 after the title's
  error, runs through (with Q$ and with P$);
- the title's line 30, run again with GOTO 30, fails every time.
So the stored line differs from the summary, and that is the lab's to
describe (basic.corpus.028).

**Mistakes in the test, kept here.** The first runs took snapshots while
the harness was still typing. One run of the variable form seemed to wait
for a key, but it did not do so again; the first disk access after the
error is slow. Wait on text the program prints, not on frame counts.

**Seen, not yet explained:** after the error, the first two keys typed
after entering a program line were lost, three times. Question 3 asks
whether the reference keeps them.

## 2026-12-15 — The lab's failures-by-cause report; CarmenWorld2 to dev; monitor.carry.001

The owner handed over the lab's report of the nine failing disks
(2026-12-14, cleared for I; sha256 48d74603...), and it is used as a map.
Its titles' partitions: softporn, OTR-S1 (Oregon Trail disk 1) and Word
Attack! are held out. Visible Computer, modem_util, SuperBase ][ and
neon are dev. The report's "Where in the World is Carmen Sandiego (2
copies)" did not say which: there are four images.

**Which Carmen.** OpenII's own MAME run of the four (40 s, no keys) left
the '}' in the top-left cell on CarmenWorld2 (held out) and carmenw2
(dev), the turn-the-disk-over disk of each pair, and not on the other
two. The owner ruled to treat the diagnosis as found: CarmenWorld2 moves
to dev (tools/corpus.py SEEN), counted as a held-out failure found.

**Not new, only exposed.** OpenII's $FB2F returned carry clear on the
12-13 build too. What changed is $FE98, which OpenII does not list: it
falls inside OUTPORT's `LDX #$36`, and since the $FE9E/$FEA1 rework
(32d1b8b) its carry-clear path sets the hook to Y/A. Entered with carry
set, OpenII's $FE98 reaches an unsupported-entry trap.

**monitor.carry.001** asks for carry in and out of $FB2F, $FC58, $FE84,
$FE93 and $FE89 (their contracts measured carry clear only), and for
$FE98's interface under both carry states.

## 2026-12-15 — $F830 met: VLINE's branch offset is also an instruction

basic.corpus.027 answer 1: a call to $F830 clears the lo-res screen as
CLRSCR does. $F830 was the offset byte of VLINE's loop branch ($F6, run as
`INC $60,X`). It is now $69:
- as a branch from $F82F it goes to $F831 + $69 = $F89A;
- as an instruction it is `ADC #$60`, which takes $F831 (VLRTS, the RTS
  basic.corpus.008 needs) as its operand and runs on into CLRSCR at $F832.
  It changes only A and the flags, and CLRSCR sets those itself.

VLINE's rows after the first run in a copy of the loop at $F89A
(VLLOOP), on the same page as the branch. A taken branch still costs 3
cycles and every row the same instructions, so VLINE stays at the
reference's 461 cycles (monitor.lores.002 answer 2). The INC at $F827
stays, so entering there is INC-then-VLINE as before.

**Rejected: the loop at $F7DA** (offset $A9, `LDA #$60`). It would cost a
cycle per multi-row call (the branch crosses a page), and worse, it
breaks reset.f8only.001: with $D000-$F7FF replaced (DOS 3.3's Integer
BASIC), the branch would land in someone else's code. Only page $F8 has a
free target: `$69` was the one opcode whose target was in a gap.

**Build: `*@at $ADDR`.** The packer could pin a unit only for an ABI jump
entry, and $F89A is not an entry. pin_at() places such a unit first (it
fails the build if the address is outside the pack or taken), and
check_units() checks that it landed there. Unit tests show each check
failing.

**Room** (VLLOOP is 11 bytes; the Monitor's pack was about 10 short):
- SCR2ASC: for a code z below $80 (low six bits), (z EOR $20) + $A0
  equals the old two-branch mapping. -4. Its one caller sets C again.
- SCROLLDN takes BAS2CALC's 9 bytes inline (its only caller). -4.
- XHEX, XPRXD, XLDA1Y end `JMP XINTCX`. -3. Merging the X routines into
  one unit to use BRA would save 8, but the pack fits worse: the small
  units had been filling small gaps. The exact packer showed this; slack
  alone does not.
Monitor pack: 47 bytes free; BASIC's: 61.

## 2026-12-14 — text80.window.002 met: odd-edge scroll, full-height HOME

The last two expected failures in test_window80 now pass.
- **COPYROW (SCROLL, SCROLLDN) from an odd left edge.** Window column 0
  is in main memory, so main memory gets the first (W+1)/2 bytes and
  auxiliary memory bytes 1 to W/2. Auxiliary byte 0 belongs to the column
  left of the window. It is copied with the rest and then put back: one
  shared run, with the byte saved before it and written after it. From an
  even edge the saved byte is the source's own byte 0, so writing it again
  changes nothing. +17 bytes.
- **HOME on the 80-column display** clears first, then sets CH := $057B
  and $05FB := CV. A window that reaches past column 79 from row 0 blanks
  the screen holes, so CH ends at $A0, as the reference leaves it. +13.

**Room, in the Monitor's pack** (it needs about 45 bytes of slack to pack;
the gaps are small):
- RESET writes $C000-$C00E (the even addresses) in a loop, -15. All eight
  are written now; INITIO writes two of them again.
- RESET reads the annunciators through $FB36 (SETTX36), whose text-mode
  and window work INITIO redoes right after, -9. With 80 columns already
  off, its SETWND writes no $057B.
- COLD sets BRKV and SOFTEV ($3F0-$3F3) from a 4-byte table, -5.
- CLRCOL calls ROWCV instead of repeating it, -2.
HMTAB went back to BASIC's pack; HCOLADJ stayed in the Monitor's. Slack:
Monitor 47, BASIC 61.

**Mutations.** Caught: the byte-0 restore read from the wrong row;
auxiliary memory one byte short; HOME without CH or without $05FB;
CLRCOL without $05FB; RESET without the annunciators; COLD one byte short
or shifted. "RESET skips $C00A" passed every test, before this change as
well: the harness's reset line clears the memory switches itself. A new
test sets all eight, resets only the CPU (as a JMP ($FFFC) would) and
checks that they are clear. One mutation survives because it is
equivalent: a single DEY also writes the odd addresses, but each one is
followed by its even partner, so every switch still ends up off.

## 2026-12-14 — $F504 fits: 27 bytes from OpenII's own Applesoft code

Entries 221 of 224; basic.corpus.025 is met in full. Image 16,000 bytes
used (15,976 before; HDOWN is 44).

**Where the room came from.** All of it came from apple.s, OpenII's own
code, not the ported MS code. The duplicate scans and peepholes in the
ported code offered about 6 bytes, none of them safe: RESLST happens to
be at $D000 but is not pinned, so its `LDA #<RESLST` cannot become an STZ.
- PR# and IN#: one body, with the hook's zero-page address in Y (a BIT
  steps over IN#'s LDY). Slot n goes through $FEA1, which writes the hook
  and nothing else, so PR#n still leaves $3E alone. -9.
- COLDST: $00-$05 (the two JMPs) became a 6-byte table copied by a loop,
  and HIMEM, FRETOP and $0800 became STZs. -8.
- HMTAB (7 bytes of data, used only as LDA HMTAB,X) moved to the
  Monitor's pack. Pack 0 packed at 46 bytes of slack before. -7 in pack 1.
- ONERRQ and CTRLC share an RTS, and ONERRQ is a BCS. -3.
Pack 1 went from 78 bytes of slack to 105. With HDOWN pinned at $F504 it
packs.

**A mistake worth keeping.** `open(p,'w').write(open(p).read() + ...)`
truncates the file before reading it. The emptied hires.s failed the build
with "HPOSN not found", not with anything that pointed at the file. A copy
taken just before restored it. Edits now read first and write second.

**Mutations.** Caught: the vector copy one byte short; ONERRQ inverted;
$0800 not zeroed (60 failures); HDOWN's third-of-screen step. Two needed
attention. `CMP #$77` for `#$78` in HDOWN is equivalent, since the only
values compared are $28, $50 and $78. PR#0 sent to the keyboard passed
every test until one set the hooks from BASIC and read both back.

## 2026-12-14 — basic.corpus.025: seven of eight; $F504 waits for room

The revised ticket, imported after the owner had the lab strike the
parenthesis at the end of answer 7. Contracts 185, all reference-measured.
Entries 220 of 223 (217 before). Image 15,976 bytes used (16,001 before):
the loops below more than paid for the new entries.

**Three Monitor entries were code OpenII already had, out of place.**
- $FBE4 (CALL -1052) is BELL1_I's tone loop: Y toggles 546 cycles apart,
  and $FBE2 is the bell's `LDY #$C0` falling into it. BELL1_I became its
  own unit, so the build pins it at $FBE2 and $FBE4 is covered with no JMP.
  The cycles match the reference exactly (546n + 5).
- $FC10 (CALL -1008) is BACKSP, and BACKSP's column-0 case is $FC1A, which
  falls into $FC20 (DEC CV) and VTAB. BACKSP and UPLINE are now inline at
  $FC10 and $FC1A, ending on VTABZ's RTS. That is 11 bytes fewer than the
  packed pair plus a JMP. Above the window's top, UPLINE now leaves the
  row alone, with A = WNDTOP and C set. Before, it went up anyway.
  STOADV's branches to them became JMPs (+6).
- $FF70 (CALL -144) is the Monitor's line loop after GETLN. MON_I now ends
  in a BRA to the line reader, placed after the loop, so $FF70 is MONRUN:
  the same 15 bytes. Each line ends at MONPR, which sets the '*' prompt
  again, since $FF70 comes from BASIC with ']'. OpenII's G leaves S 6
  lower, not 4. Either way a NEXT after it fails, as the answer says.

**BASIC lost bytes by losing OpenII's own additions.**
- `MID$` with length 0 and `HTAB 0` were errors only because OpenII had
  added checks (from AS pp.50, 61). The reference keeps the code's own
  behaviour: the empty string, and 256.
- `$E6FB` makes no type check. CONINT now enters POSINT after its CHKNUM;
  answer 4's other rules ($A4, the fraction dropped, CHRGOT's flags) were
  already true of the original code's QINT. CHR$ and PDL get their own
  CHKNUM (+6), or `CHR$("A")` would say ILLEGAL QUANTITY.
- LIST in a program goes on: it no longer drops NEWSTT's return, and it
  ends with a CR, two when it stopped at a line past the range. Cold start
  had used LIST's tail as "a CR, then READY"; it has its own now. The
  extra CR shows in a direct LIST too (one code path). Answer 6 measured
  it in a program only, so test_list_ranges records that.
- Room: two unrolled store runs became loops. DEF FN's restore saves 11
  bytes; a new variable's five zeros save 8. Only memory shows the second
  (the fifth byte is never read), so a test checks a new variable's seven
  bytes.

**$F504 is NOT MET, for room.** It needs about 44 bytes at a fixed address
in BASIC's region: within a group of eight rows $27 + 4, otherwise the next
group or third. Pinned at $F504 it splits a 217-byte gap. Pack 1 then has
28-39 bytes of slack, and no packing was found even with ten times the
search budget. Split (15 bytes at $F504 and 30 packed), pack 1 still fails;
put in pack 0, the exact search proves no fit. Both versions were checked
outside the image against every example in the answer and a walk of all
192 rows on both pages. The fast path takes 20-21 cycles against the
reference's 23. The test stays an expected failure until about 25 more
bytes are found.

Mutations caught: $FC1A's BEQ for BCS; the tone's WAIT constant; $FF70
without MODE cleared (it needed a stale-mode case to show); $E6FB with its
check; CHR$ without one; HTAB and MID$ with their old checks; LIST dropping
NEWSTT; LIST without the extra CR; both loops one short (the second only
once the new-variable test was added).

## 2026-12-14 — Monitor compaction, first step: $FEB9, $FE9E, $FEA1, SCROLL's $05FB

Entries 217 of 220 listed (216 before). Image 16,001 bytes used (15,998
before this step's three entries and the $05FB write; 16,019 at 9938aae). Of
basic.corpus.027's NOT MET, $F830 is still open, along with
text80.window.002's odd-left-edge scroll and full-height HOME.

**Where the room came from.** Pack 0 ($F800-$FFF9) had 37 bytes free, ~15
of them in gaps of one or two bytes that no unit fits. Pinning $FEB9's 13
bytes failed to pack; an exact search (outside the build) showed that no
order of the units fits, not just that the search ran out of steps. What
paid:
- Monitor dispatch. The commands handled in the internal ROM (CXCMD)
  now come first in CMDCHARS, so one compare with CMDCXN routes them. The
  rest go straight through CMDTAB. M, V, ctrl-Y, ctrl-B and ctrl-C name
  their routines directly (MOVE_I, VERIFY_I, USRADR, BASIC's starts), with
  no 3-byte stub each, because MONITEM's caller sets M_NONE after any
  handler that returns. -17 in the command table, about -25 in stubs; -6
  in c3's table.
- Splitting text40's unit before BASCALW, so the packer can use a gap it
  could not fill before.

**What the reordering broke, and how the tests found it.**
- The CPX that splits the dispatch clobbered C, the "a number came first"
  flag: 38 Monitor tests failed until a PHP/PLP was added round it.
- CXPRIN tells ctrl-P from ctrl-K by bit 2 of X. In the new order the pair
  had to sit at positions where that bit still tells them apart.
- The mini-assembler leaves through four PLAs, since MONITEM's two calls now
  sit under it. No test noticed a mutation to two: one now checks that S
  is unchanged at the prompt after three `!` sessions.

**The packer learned page boundaries.** Repacking moved the 40-column
clear's loop across a page boundary, which costs a cycle per cell (960 a
HOME). The TestCost tripwire caught it. Units can now carry `*@samepage FROM
TO`. After packing, a gap whose units break such a pair is put in another
order, keeping the packer's choice of gap, and the build is refused when no
order works. Three unit tests check this and fail with the repair off.

**$FE9E and $FEA1 sit inside OUTPORT.** Answer 3 makes $FE9E a branch on
the caller's Z, and $FEA1 the slot case. OUTPORT is now laid out with
both addresses starting instructions. The test of A, then OUTPORT's CLC,
come just before $FE9E, followed by a one-byte NOP so that $FEA1 starts
an instruction. The tail sets Z and clears N with a BIT of the $00 operand of
`LDY #$00`, which leaves C alone (both entries keep C). SETKBD_I now does
its own CLC. Mutations: the old CMP/CLC tail fails the C check; BNE for
BEQ fails 169 tests; SEC in SETKBD_I fails only the
monitor.setkbd.entry.001 contract, so the unit tests do not see it, but the
contracts do. Answer 3 also says Z on return follows the low four bits of
A. Every measured return, the titles' and OUTPORT's own, has Z set, so
the tests check Z set. The answer's $C015/$C007/$C006 accesses are not
copied: OUTPORT has no need of the internal ROM.

**$F830 stays NOT MET, for timing.** It is the offset byte of VLINE's
loop branch, which runs as INC $60,X. Making it a harmless byte (a 2-byte
read, $F5 $60) means the loop's target moves off $F827, which costs 2
cycles a row. VLINE matches the reference's 461 cycles exactly today
(monitor.lores.002 answer 2), and that test fails with the change. It is
left until a layout is found that keeps both.

## 2026-12-14 — basic.corpus.027: what the CALL ranking found

One ticket; contracts 185, 184 reference-measured. Entries 216 of 219
listed (213 before); the image is unchanged, byte for byte.

**Five of the addresses were never the ROM.** $FF15 (20 Algebra Mentor
disks), $E6A4, $F8CE, $F7E6 and $D193 are the titles' own code in the
language card's RAM (answer 2). The recorder took a fetch for a ROM
entry when the byte fetched matched the candidate's byte there, and
code a title copies into the card from the ROM matches. It now also
reads $C012: with the card's RAM read, $D000 and up is RAM. A MAME
self-test copies the candidate's $F800-$FFFF into the card and calls
HOME there and then in the ROM; only the second counts, and without the
$C012 test both did.

**Three were already right.** $DD6A, $E6F5 and $DEB8 are CHKNUM, GTBYTC
and CHKCLS, which sit there because the units around them are pinned by
neighbouring entries. Listing them as jump entries pins them by name and
costs nothing. Tests state answers 3 and 4.

**$F3D9, $F3DB and $F3DE** (HGR2 without showing page 2) were right by
the layout of the ten bytes at $F3D8: the second and third instructions,
and the first instruction's operand, which runs as EOR $C0,X. Tests now
hold that layout; reordering the instructions or changing the page byte
fails them.

**Not met, for room: $FEB9, $F830, $FE9E and $FEA1.** Each needs code at
a fixed place in the Monitor's region. $FEB9 (CALL -327, how
WingsOutOfShadow and vaults_of_zurich run the Monitor's MOVE) is 13
bytes; pinned there, or as a JMP to a packed body, it leaves a 17-byte
unit that no gap can take, with 37 bytes free in all. $F830 is the last
byte of VLINE's loop branch, which as an instruction is INC $60,X before
CLRSCR. Expected failures state all four. They wait for a compaction
pass of the Monitor's region. $FE98 is left: the lab withheld two of
the bytes it changes, as their values follow from the ROM.

PopEye jumps into BASIC at 263 places in the middle of routines, as a
tracer would. Matching that would mean copying the reference's layout,
so it is not a goal.

## 2026-12-14 — the entry recorder learns BASIC's CALL

Contract basic.corpus.027; contracts 185, 183 reference-measured.

WingsOutOfShadow and vaults_of_zurich ran on one build of the 80-column
work and broke on the next, and `--entries` showed nothing to explain
it. Both do CALL -327, $FEB9, which OpenII does not list. The recorder
counts a transfer into the ROM when the instruction before it was
fetched from RAM; BASIC's CALL jumps from the ROM (`JMP (POKER)`), so
every address a BASIC program CALLs had been invisible to the ranking
since the ranking began. The jump now has a label (`CALLJ`, no byte
changed), the recorder takes its address (`record_entries` `call_via`)
and records the next candidate-ROM fetch after it as kind "basic", and
`tools/corpus.py` passes this build's `CALLJ`. A self-test runs `CALL
768` (RAM: not recorded) and `CALL -936` (recorded), and fails without
`call_via`; two breaks of the Lua rule were each caught.

The same run showed that most of the ranking was noise: BASIC's own
function dispatch, a JMP in zero page ($90, JMPER) to the routine of
CHR$, PEEK, LEN and the rest, counted as a jump from RAM into the ROM.
461 titles "entered" $F64C that way. Those are where each ROM keeps its
functions, not addresses a program chose, and the ranking leaves them
out now. What is left, from the 30 s run of the development partition:
four CALL targets ($FEB9, $F3DE, $F3DB, $F830), $FF15 from 20 Algebra
Mentor disks, and a tail of addresses one or two titles call. Those not
asked about before are basic.corpus.027.

## 2026-12-14 — what text80.window.001 left open; a boot block's cursor; neon

Three tickets: text80.window.002, reset.slotboot.002 and basic.corpus.026.
Contracts 184, 183 reference-measured (basic.corpus.025's ticket waits for
its revision). The image goes from 16,024 to 16,019 bytes.

**A fix of the last commit's that was wrong.** In a window of fewer than
two rows the scroll has nothing to move. 9696b3c left $2A-$2B alone
there, because the committed build had; the reference writes the row's
address (answer 7), which is what the first rewrite of the scroll did
before that change took it back. Put back, and the tests say so now. The
lesson is the one the comparison tools keep teaching: "the same as our
last build" is a guess about the reference, and a fuzz comparison
between two of OpenII's own builds finds differences, not errors.

**$05FB.** HOME, CLREOP, CLREOL and SCROLL leave it equal to CV with the
80-column display on (answer 6). The three clears do now. SCROLL does
not: its room at $FC70 lacks two bytes for the test and the store, the
room it has left is itself a gap the packer fills, and a 6-byte helper
fits nowhere in the Monitor's region, whose free bytes are in pieces of 1
to 4. The packer finds no fit even with ten times its search budget.
An expected failure says so.

**The cold start's banner.** OpenII printed its banner through COUT,
which left CH at $0F when a card's boot code took over; the reference
leaves 0 (reset.slotboot.002 answer 1), and UCSD_2's boot code prints
from the cursor, so its whole screen was 15 cells late. The cold start
now draws the banner as $FB60 does, centred and stored directly, which
leaves the cursor at the top left (monitor.fb60.banner.001 answer 3).
That is also 5 bytes shorter.

**The clear's loop again.** Moving units shifted the 40-column clear's
loop back across a page boundary: TestCost, the tripwire from the last
commit, caught it (20,010 cycles for HOME against a limit of 19,300).
CLREOLX now sits in front of the clear so that, where the packer puts
the unit, the loop lies inside a page. That only holds for this layout:
the tripwire stays the guard.

**neon** checks two totals of $F800-$FFFF. The owner decided on the
ticket that it is defective software, since it rejects every compatible
clone ROM the lab tried and some Apple machines too, and that OpenII is
not obligated to match its totals. README.md now has a list of known
incompatibilities, with neon on it. The ticket's sign for the totals
($54 and $5D in the title's RAM) shows that one sample of the display
page was never a sign at all: neon flips pages whenever a total is wrong.

**Not done, and measured:** PR#0 after PR#3 turns the firmware off
inside the line and cuts each 80-column row to its first 40 characters
(answers 1 and 2), and with the display on and the firmware never
started the reference still prints into 80-column cells (answer 5).
Both are more code than the image has room for.

**Checked.** The suite, contracts and smoke; four changes to the new code,
each built and run: the banner's is caught by reset.slotboot.002, the
others by tests, one of them only once the 40-column holes test also
looked at $05FB.

## 2026-12-14 — the text window with 80 columns on; an image with no six bytes free

Ticket text80.window.001, for five titles of the lab's table (zlink,
MousePaint, WarezLister, PHASOR1, PointToPoint). Contracts 181 to 182,
180 reference-measured and two pending (basic.corpus.025, whose ticket
waits for a revision, and text80.window.002, new here). Tests 789 to
820, three of them expected failures. The image goes from 15,984 to
16,024 bytes.

**What the reference does, and what OpenII did.** The window is in
columns of the display that is on. After PR#3, SETTXT, INIT, SETGR and
TEXT leave it 80 wide; OpenII always left 40, so every line of
WarezLister's page broke in two. WNDLFT is the column itself: a row's
address is its base plus half the left edge, and the cell is that plus
half the column counted from the edge. OpenII added the whole left edge
and then half the column, so PointToPoint's box, in a window from column
21, stood at 42, and the program selector's names in column 7 instead
of 5.

**What changed.**
- `SETWND` takes the width from the display: 80 when the display switch
  is on and bit 6 of $04FB is clear, and then $057B is 0. The bit is
  OpenII's own choice: it gives the answer for every value the ticket
  reports ($01 and 0 are 80, $FF is 40). The lab holds eight more values
  back (its note (a)); nothing here needs them and they are not asked for.
- `BASCALW` adds half of WNDLFT with the display on. `STORECELL` and
  `LOADCELL` share `WIDEY`, which turns the column into a byte and a bank
  with the edge's low bit carried in.
- The 80-column clear (`CLEOWC`, in the $C400 ROM) takes an odd left edge.
  A window that runs past column 79 is not cut off on the reference: the
  clear goes on into the bytes of the row eight further down, and at full
  height into the screen holes and $0800. OpenII does the same with no
  code for it, by not clipping: the columns are plain arithmetic on BASL.
  PointToPoint sets such a window (left 21, width 80).
- CLREOL and CLREOP called directly take a CH that the program has moved
  (HTAB, POKE 36) as the column, and $057B takes it.
- The scroll copies any width from an even left edge.

**A change in the wrong place, and what found it.** The moved CH was first
taken up in `CURCOL`, which is where the Monitor's clears get their
column. BASIC's comma and TAB(, LIST's wrap and the output hook read the
same routine, and for them text80.cursor.002 answer 3 says the opposite:
after `HTAB 64: PRINT ,;"X"` the X was no longer in column 79. The new
tests passed, and so did the modules run beside them while working; the
whole suite, run once the work looked done, had 14 failures and 3
errors: this one, 13 of the scroll's cycle limits and three of the
build's self-tests (both below). The rule is now a routine of its own
(`CLRCOL`) in front of `CURCOL`, called by the two clears and nothing
else. A module's tests say the new thing works; only the suite says
nothing else changed.

**Cycles.** The scroll's limits (two tests, one of twelve cases) failed
because `BASCALW` tests the display switch now, and the scroll worked out two row addresses
for every row it moved. It works out one: the row just read is the next
row to fill. A 40-column scroll takes 18,594 cycles (20,138 before this
work; the reference's line feed that scrolls takes 15,140) and an
80-column one 35,173 (36,350). The clear's loop had also landed across a
page boundary, where its branch takes a cycle more, 960 times a screen:
20,096 cycles for a 40-column HOME against 19,059 with the loop inside a
page (18,793 before). `TestCost` is a tripwire for both. What did get
slower and stays slower: a character on the 80-column display, 320 cycles
against 293 (the reference: 274, text80.basicout.entry.001), because the
cell code the store and the load share is a subroutine now: that is
what made the work fit.

**Not met, for want of room** (three expected failures in
`tests/firmware/test_window80.py`, each marked NOT MET):
- a scroll in a window with an odd left edge moves the wrong column at
  one side (about 20 bytes in the Monitor's region);
- after a HOME in a full-height window that runs past column 79 the
  reference leaves CH $A0 and $05FB $00; OpenII leaves 0 and $A0 (about
  10 bytes). Whether that is worth copying is the owner's to say.

**The image is full.** The Monitor's region has 32 bytes free in 18
pieces, the largest 4; BASIC's 67 in 30 pieces, the largest 5; the
internal ROM 4 bytes in all. `XPUTMSG` moved from $C400 to $C800 to make
room for the clear. Two things broke that had counted on spare room:
- `fill_trap_addr` looked for six zero bytes past every symbol to find an
  unused address for the trap tests and the smoke run. There is no such
  run any more, and five zeros can be four bytes of fill after an operand
  of $00. The build now writes the runs it did not fill to
  `openii.sym.json` (`unused`), and the helper takes the longest of them
  in $D000-$FFEF and checks it against the image.
- three of the build's self-tests added an instruction to `text80.s` to
  see the build refuse it. With $C800 full the build refused the size
  first, so the tests failed for the wrong reason. Each now puts its
  fault in place of an instruction of the same length.

**Two titles that broke, and what they were.** The first 30 s comparison
of the development titles with the committed build (1,350 of 1,426 the
same) had WingsOutOfShadow and vaults_of_zurich stop at a break where
they had run. It was not the new code, and finding that out took three
tools:
- every listed Monitor entry called on both builds from 24 40-column
  states, registers, flags, zero page, text page and switches compared:
  no difference;
- 1,500 random states, any byte for the window and the cursor, all of
  main memory compared: two differences. The rewritten scroll wrote
  $2A-$2B in a window of fewer than two rows, where nothing is copied and
  the old one left them; and a window of width 0 (the old loop copied
  256 bytes a row there, the new one none). The first is put back, with
  tests; the second is left, and both are asked of the lab;
- with that mended the two titles still did not match the committed
  build: they ran further than on it. $50-$51 read at a few frames of
  each run say why: both do CALL -327, $FEB9, which OpenII does not list.
  On the committed build that was the middle of the cell store, on the
  first new build something that broke, on this one the last byte of a
  routine, which returns.
`tools/corpus.py --entries` did not show it and cannot: it records
transfers from RAM into the ROM, and BASIC's CALL jumps from the ROM. So
every unlisted address that a BASIC program CALLs has been invisible to
the ranking. The recorder is to learn the CALL statement next; $FEB9 and
what else it then finds go into one contract. Until then the two titles
run or stop as the layout falls.

**Checked.** 26 changes to the new code, each built and run on a
baseline shown to pass first. One lived: the clears writing $057B with
40 columns on, where the firmware may never have been started. It has a
test now, and all 26 fail one. text80.window.002's setup gives a width
of $28 on the build before this work. zlink, WarezLister and PointToPoint in MAME at 30 s show the
ticket's reference screens line for line. PHASOR1 is not among this
side's images, and neither of its two MousePaint images reaches a
selector, so those two are asked of the lab (text80.window.002, with
PR#0 after PR#3, where the reference goes back to 40 columns and OpenII
does not). The 30 s comparison of the development titles with the committed
build: 1,351 of 1,426 the same. Of the 75 that differ, the five titles
of the ticket that are here do as the ticket says, WingsOutOfShadow and
vaults_of_zurich run further (the $FEB9 above), neon is on another
hi-res page at 30 s (it flips between the two pages every few seconds
on both builds, so one sample says nothing), and the rest change their screen at some
sample with the same outcome. Six change outcome: EpyxSCHOOLGRFX1 and 2
and BigMac(2e) trap at another address in the same empty slot's space
(the reference gets no further, basic.corpus.013), Pegasus_2 as ever,
and TAKE1DTA, blank in every build, which is classed by where its PC
happens to be.

**From the owner, a note of the lab's on neon and UCSD_2** (a map; both
are development titles). Seen here on OpenII's own build: neon reads all
2,048 bytes of $F800-$FFFF once from $19C9, and goes on flipping
between the hi-res pages whatever the sum (256 variants of one unused
byte, sampled at 30 s), so the page shown is not the sign to sweep by; and UCSD_2 gets as far as its
boot block's own message when the cold start leaves the cursor in column
0, which is where OpenII's own $FB60 routine leaves it
(monitor.fb60.banner.001 answer 3) and not where the cold start's banner,
printed through COUT, does (column 15). Neither is in this commit.

## 2026-12-14 — three decisions of the owner's

- $F9A9 stays unserved. Pegasus_2 does not run on the reference either
  (basic.corpus.019 answer 4), so there is nothing to gain, and a break
  put there on purpose would be the one byte in the image chosen by
  someone who had read the struck part of that ticket's first version.
  The title goes on landing in whatever the layout puts there: a
  difference in a build comparison that names Pegasus_2 is this, and is
  not looked into again.
- A ROM byte that a title reads and tests: the lab may state the value
  the title accepts, and a contract may ask for it. The byte tested, as a
  value software requires; not the bytes round it and never code.
  `docs/lab-brief.md` says so now. `tools/bytesweep.py` stays for the
  cases where nobody has said.
- The four held-out titles whose diagnosis reached this side (HealthTest,
  best_of_muse, MicroBarMate1, WarezLister) stay in the development
  partition. A fifth is asked about first.

`CLAUDE.md`, `README.md` and `docs/testing.md` gave the test tiers' times
as they were months ago (the suite "~3 s", contracts "<1 s", smoke
"~5 s"). Measured on the gate at 3fc5c74: 209 s, 39 s, 29 s, and 4.6
minutes for the whole gate. One module of BASIC tests takes 29 s.

## 2026-12-14 — three string routines and one instruction at $FE12

Ticket basic.corpus.024, for the two titles that the first true 30 s
comparison turned up. Entries 212 to 216; contracts 181, 179
reference-measured and two pending; tests 773 to 789. The image is the
same size, 15,984 bytes.

HomeFilerDemo calls $E3D5, $E42A and $E604: room for a new string, a
temporary of the descriptor in the FAC, and letting a string go. All
three are routines of the port, and the layout says so too: STRINI and
PUTNEW lie 85 bytes apart on the reference and here, and FRETMP already
stood on $E604, seven bytes after an entry fixed earlier. What had to
change:

- PUTNEW cleared the rounding byte $AC, which the ticket's list of writes
  does not have. Taking that instruction out also made the distance from
  PUTNEW to the collection's entry at $E484 the reference's, 90 bytes: two
  facts from different tickets agreeing.
- The unit had to be cut to be fixed in place. STR$ in front of it would
  have run three bytes into another fixed routine, so it is a unit of its
  own and jumps to the copying part (one byte more). The collector behind
  it is 57 bytes longer than the reference's up to its entry at $E51B, so
  it could not stay attached: the unit ends before $E484, where a jump to
  the collector stands as before. The branch that ended the unit became a
  BRA; it always branched.

The collector itself is the port's and is left alone: with nothing to
collect it takes 274 cycles to the reference's 268, and it clears $8A,
which the reference's does not write. The ticket says a collection with a
temporary in use was not followed up; that is a question for later, if a
title shows it.

Word Attack Editor does not read the ROM, as the contract supposed. The
"300 addresses read twice" were the emulated processor's extra bus cycle
on a store into the language card's RAM: the title was copying itself
there, and the recorder counted reads at ROM addresses without asking
which memory was selected. The contract's premise was wrong and the lab
said so. What the title needs is at $FE12: its own code, running in the
language card's RAM at $FE0F, switches the ROM in under itself, and the
next instruction fetched is the ROM's, with a status byte and an address
on the stack as an interrupt leaves them. The reference resumes the
program from that frame. Here that is one RTI, an inline entry. No call,
jump or return goes there, so no entry recorder shows it; the lab found
it by watching the language-card switches.

The lab flagged that answer for the owner: saying what the ROM does at
$FE12 fixes the instruction there, and so one byte. The owner had it
imported as it stood. It is the same kind of fact as an identification
byte: something a program executes or tests, stated as behaviour.

On the candidate after the change, in MAME: HomeFilerDemo shows the
ticket's screens at 20, 30 and 60 s, line for line; Word Attack Editor
executes no BRK and is in its own loop at $15D4 at 60 s. Sixteen tests,
ten mutations of the source, each caught.

The build against the one before, 1,424 development titles for 30 s:
1,400 identical at 5, 15 and 30 s. Of the other 24:

- HomeFilerDemo and Word Attack Editor are mended, and so is a third
  title nobody had asked about: DesignersPencil stopped in a BRK at $3425
  at 17.6 s and now goes on to its picture. The same loader, by its
  timing.
- QUESTRN0 runs again: what lies at its unlisted $F504 moved once more.
  Nothing is mended there (basic.corpus.025 asks).
- Pegasus_2 shows a break display where it showed lo-res rubbish. It
  jumps to $F9A9, which is not listed, and executes a BRK in the same
  frame on both builds; only what follows differs, because the Monitor's
  units moved to make room at $FE12. Broken before and after; $F9A9 waits
  for the owner.
- Nineteen are the timing-sensitive titles: a marquee, a spinner, a
  blinking word, a hi-res page caught on the other flip. Both regions'
  units moved this time.

A checker that was not one, caught in time: the ten mutations were first
run while one of the new tests still failed on the unmutated build (the
collection's cycles), so every one "failed" for that reason alone. The
mutation script now runs the tests on the clean build first, and the ten
were run again.

## 2026-12-14 — the lab's table of causes; STR$ kept its text in the buffer

The owner handed over a table from the lab: nine causes for fourteen
titles that still differ. It is a map. Each row was tried on OpenII's own
image in the simulator before anything was written.

One row was OpenII's own bug and is mended. STR$ of a positive number left
its text in the buffer FOUT writes: the port's change that drops the sign
place moved the start from $00FF to $0100, and the string routine copies
only what lies in page 0 or 2, so that PRINT can hand it the same buffer
without taking string space. A second STR$ overwrote the first:
STR$(12)+STR$(34) gave 3434, and midway_campaign printed 0000 for 1200.
STR$ now finds the length itself and joins the routine where it copies.
The image is 4 bytes smaller (15,984). Two tests, both shown to fail on
the build before: results outlive the buffer; STR$ takes exactly its
length in string space and PRINT of a number takes none. No test had put
two STR$ results side by side: every one printed its result at once.

The build against the one before, 1,424 development titles for 30 s:
1,405 identical at 5, 15 and 30 s. MIDWAY shows 1200 where it showed 0000.
Fifteen are the timing-sensitive titles again (run once more, twelve show
no text cell differing and three one or two: a cursor, a register in a
break display). HomeFilerDemo and Word Attack Editor differ once more
because code moved (basic.corpus.024). One is new: QUESTRN0 calls $F504,
which is not listed; it went on with the old layout and stops with ?SYNTAX
ERROR with this one. Not caused by STR$, found because of it, and asked in
basic.corpus.025.

The other rows need the reference and are questions now:

- basic.corpus.025: HTAB 0 (the manual says 1 to 255, the table says the
  reference takes it); a length of 0 in MID$, LEFT$ and RIGHT$ (the
  manual's ranges again); the FAC for which $E6FB returns where OpenII
  reports the error (OilRig); $FC10, $FF70 and $FBE4, which three titles
  CALL; a LIST inside a program; and QUESTRN0's $F504.
- text80.window.001: with 80 columns on, SETTXT sets the window 40 wide
  here (TEXT after PR#3 wraps at half the screen), and a left edge of 21
  puts text at column 42, because the row address has the whole left edge
  added and the 80-column cell is found from half the column. Both
  reproduced; what the reference does with an odd left edge decides the
  mending.

Two of the fourteen titles were held-out: MicroBarMate1, the only title
for its row (a LIST inside a program ends the program here), and
WarezLister, one of four for the SETTXT row. The partition was checked
before the rows were used, except for one LIST probe on OpenII's own image
that ran first and was left unused until the owner ruled. The owner moved
both to development the same day, as HealthTest and best_of_muse before
them (SEEN in tools/corpus.py); the LIST question then went into
basic.corpus.025. Held-out is 364 runnable titles now, development 1,426.
Visible Computer is left alone: it waits for the BASIC region to be
compacted. (Superseded 2026-12-15: as a snapshot crack it is not fixed.)

Entries 212; contracts 179 to 181, 178 reference-measured and three
pending; tests 771 to 773.

## 2026-12-14 — the signature at $FB09 reads 'OpenII[]'

The owner's choice: 'OpenII[]' in place of 'OpenIIz_'. Two bytes change,
$FB0F and $FB10 ($FA $DF to $DB $DD); no code moves. The sum ProDOS
takes over the eight bytes is the same, $75: the seventh byte is one more
and counts double by the time the eighth, two less, is added. Tests 770 to
771; contracts 179 as before (basic.dos.004 now expects 207 221 from its
two PEEKs).

What the lab measured, it measured with 'OpenIIz_' (basic.dos.004 answers
2 and 3: those bytes patched into the reference, and the 166 images that
read them). That stands for the new bytes only as far as the rule is
right, so OpenII's own runs were added, on its own image:

- The build before against this one, 1,424 development titles for 30 s:
  every screen at 5, 15 and 30 s the same. With no code moved there is no
  timing to differ, and nothing did.
- The control, the same titles with one bit of the signature wrong ($FB09
  XOR $01): 65 differ, 62 ProDOS disks and 3 that the scan calls DOS 3.3.
  37 say UNABLE TO EXECUTE BASIC SYSTEM, 15 ask for 128K, and 13 stop or
  go on in some other way. So the comparison can see a refused signature,
  on 65 titles, and with 'OpenII[]' it sees none.

Not measured: the new bytes on the reference, and the held-out titles.
A lab run would close that; none was asked for, since the rule has now
passed twice with different bytes and failed on a changed bit both here
and in the lab.

## 2026-12-14 — a held-out title fails at an address nobody listed

Tickets basic.corpus.021, .022 and .023. Entries 211 to 212; contracts
176 to 179, 178 reference-measured and one pending (basic.corpus.024);
tests 743 to 770. The
image is 3 bytes larger: 15,988 used. Free: $F800-$FFF9 64, BASIC 62 (65
before), $C400 1, $C800 12.

$DF83 (basic.corpus.022). The ticket confirms the write-up below and adds
191 direct calls. OpenII's string comparison, entered at its call that
frees the first string, is that routine: a label and an entry, and the
build lays the comparison so that the label falls on $DF83. No instruction
changed. Registers, the FAC, $AC and every byte written agree in all the
cases tried: the eight pairs for each $16, unsigned characters, the high
bits of $16, $11 left alone, I and D as on entry, and the six cases of
temporaries let go. Cycles are 2 fewer than the reference's in every case
with D clear (490 against 492 for "AB" and "AC"; 5,562 against 5,564 for
255 equal characters). With D set a result of 1 comes back as A $47, as on
the reference, in 604 cycles against 618; the tests hold only that D stays
set. 13 tests, 16 mutations, all caught; two had to be redone at the same
code size.

The byte at $E005 (basic.corpus.023). The lab: exactly one value of that
byte sends best_of_muse on to $D683, OpenII's three values so far are not
it, and the value is withheld; it adds that the title can be asked. The
owner allowed that on 2026-12-14. tools/bytesweep.py boots a development
title on 256 variants of OpenII's own image that differ in one byte and
reports which watched ROM addresses the title enters: for $E005, one
value, $D4, gives the jump to $D683 from $13B2 and the other 255 the jump
to $E5AD from $139F. That is the lab's count. The value is one more that
OpenII holds because software depends on it, like the identification
bytes and the entry addresses themselves; what is new is only the source,
a title's behaviour on OpenII's own machine in place of a document or a
ticket. The warm start now calls the stack reset through a three-byte jump
in the prompt's unit, which MAIN on $D43C holds in page $D4, so $E003 is
20 68 D4 and the bytes from $E006 on are as they were: 3 bytes and 3
cycles. On the new build the title jumps to $D683 at frame 386 and calls
$FC22 six times at frame 418 (the reference: 387, and 418 to 421).

Why it had matched anyway. The lab found OpenII's screens for this title
equal to the reference's on 7c557b3's build, pixel for pixel, although
the byte was wrong. OpenII's own run shows the path: the jump to $E5AD
landed in the sine routine, which happened to return, and the title went
on. A match by what lies at an unlisted address is no match to rely on:
cb3b097 had other code there and the title failed.

The comparison, and what 15 s had hidden. tools/corpus.py took its
snapshots at 5, 15 and 60 s as far as they fell inside the run, and left
out the run's own end: --seconds 30 stopped at 15, and a first "30 s"
comparison here was a 15 s one. A run is now looked at when it ends (one
test, shown to fail on the old line). The real comparison, this build
against 22e5965's, 1,424 development titles, 30 s each: 1,388 identical at
5, 15 and 30 s. The other 36, run again for 60 s with the entry recorder:

- 15 are the same at 60 s.
- 15 have the same outcome and another screen: a marquee two or three
  characters along, a spinner in another phase, MindPursuit2's break
  display with A one apart; two of them show no text cell differing on a
  second run. Moving code changes which branches cross a page, and so the
  timing, by a fraction of a percent.
- FANTA_2 and Xyphus1 are on the other hi-res page and ZoomGrafix's bar is
  further on: animations.
- HealthTest goes on past line 35. Its entries after the return are the
  ticket's: $FE95 from $BF5D, then $C305 from $BF57.
- HomeFilerDemo calls three addresses that are not listed, $E3D5, $E42A
  and $E604, first at 16 s, and shows a row of '@' on one build and a
  nearly blank screen on the other. Wrong on both, and not seen before
  because nothing looked after 15 s.
- Word Attack Editor executes a BRK at $379F at 17.5 s on both builds;
  only what follows differs. Before it, code at $1540 reads some 300
  addresses spread over the ROM, a different set on each build.

basic.corpus.024 asks about the last two. best_of_muse's screens are the
same on both builds, as the lab found: only its path changed. A run of
the whole partition for 30 or 60 s with the entry recorder is the next
survey: titles that first leave the listed entries after 15 s have not
been counted yet.

A trap in the mutation runs. A tool restored by copying it back tested as
still mutated: the mutated file and the restored one had the same size
and the same second, so Python used the stale compiled copy. Remove the
compiled copy, or touch the file, after restoring.

$AC after $DF5D and $DF60 (basic.corpus.021). Both always write $00 to
$AC, the FAC's rounding byte, whatever it held, and $EB2B then stores 1 or
0 exactly. That is what
OpenII did, by choice and unmeasured, since the two became a load and a
jump to the conversion from a byte (the section below); the two tests that
allowed $AC as "not measured" now cite the answer. New from the ticket: I
comes back as it went in, and $EB2B's rounding with $AC set by hand ($80
and above add one in the last place, a FAC of zero is stored as zero).
OpenII matched all 45 cases before a test was written. Four tests; eight
mutations, all caught. Two of the eight replace two that would not build
because they made the code longer. Cycles 347 and 240 against 351 and 244,
as before.

What came in. The lab's survey of the build that became fabdef6 found one
disk that matched the reference before and fails now, HealthTest, and wrote
up why; the owner handed the write-up over. The disk's DOS code in RAM
jumps to $DF83 with the ROM selected. On the reference that address
returns, and the program goes on. On OpenII it has never been a listed
entry, so what lies there is whatever the layout put there:

| Build | At $DF83 | A call there |
|---|---|---|
| cb3b097 | inside an address table | runs off into data |
| ff394fa, e5b5e52 | inside the catalogue code | returns; $E0-$E1 change |
| fabdef6, 0796e87 | inside an instruction of the tape code | adds one to $9F, sets bits in $B1 |

$B1 is the first byte of CHRGET, so the next statement is a syntax error:
the lab's account, and these bytes agree with it. Placing $DF5D and $DF60
(basic.corpus.020) is what moved the tape code there.

Failure category: an address a title reaches by its own mistake, which
works on the reference because the code there happens to return. It can
only be found by running titles; a listed entry is the only thing that
holds an address still.

The held-out partition. HealthTest was a held-out title, and the rule is
that held-out results validate and never choose what to fix. The lab does
not have the partition, so its write-ups name titles from both. The owner's
ruling, 2026-12-14: fix it, and move the title to the development partition
on record (tools/corpus.py SEEN, with the date and the reason; two tests,
three mutations caught). So the count stands as: one held-out regression
found by the lab's survey of fabdef6's build, since looked into. Runnable
held-out titles 368 to 367, development 1,422 to 1,423. basic.corpus.020
had named only development titles from the earlier report for the same
reason.

The same for best_of_muse, the same day. The lab's report of 2026-12-13
said that this title reads the ROM byte at $E005 and, on the reference,
then jumps to $D683; basic.corpus.020 left it out as held-out. The owner
moved it too: a second held-out regression found by the lab's surveys (it
matched on 665aa15's build and failed on cb3b097), held-out 366,
development 1,424. CatsMeow, the third held-out title those reports name,
stays where it is: it needed $D683, which development titles had already
justified.

Failure category: a ROM byte read as data. $E005 is the third byte of the
warm-start entry. In OpenII that entry begins with a call of the stack
reset, so the byte is the page the stack reset lies in, and it moved with
the layout: $ED, then $D3, now $D6, held there since $D683 became a listed
entry. With $D6 the title still takes its other path, a jump to $E5AD,
which is not a listed entry and lies in the sine routine today (OpenII's
own run, 40 s: hi-res page 1 from 10 s on; whether that is the right
picture is the lab's to say). basic.corpus.023 asks what the title tests,
as the set of values that send it to $D683, without the reference's value.
If only one value will do, the lab is to say just that, and whether the
value may be stated is the owner's decision. Any page from $D0 to $F7 can
be met by the layout in original code: the warm start's first instruction
only has to address something laid in that page.

What the comparison here could not see. Before fabdef6 was committed its
build was compared with e5b5e52's over the development partition at 5 and
15 s. HealthTest fails at 16 s. A layout change can break a title at any
time, so a build that moves code gets a 30 s snapshot as well from now on
(the first one is above).

A trial first. Before the ticket, a scratch build with a label and one
entry returned the write-up's registers, FAC and $AC in 489 cycles (the
reference 491). It went into the tree only when the ticket for
basic.corpus.022 had been reviewed: a report is a map, not an answer.

Left alone. The write-up says OpenII's $F88E returns other values in A and
X than the reference, and withholds the reference's, which come from a ROM
table. $2F, the only byte this title reads, agrees for all 106 opcodes it
tries.

## 2026-12-13 — five more addresses; a shape's first byte; a line feed below the window

Tickets basic.corpus.020 and monitor.lf.002. Entries 206 to 211; contracts
175, all reference-measured, and one new one pending (basic.corpus.021);
tests 722 to 743. (The section below said 723, and so does the message of
commit ff394fa: one too many.) The image is 5 bytes smaller: 15,985 used.
Free: $F800-$FFF9 64 (55 before), BASIC 65 (67), $C400 1 (3), $C800 12.

What the tickets changed.

- $D683 and $F280. OpenII's stack reset and FLASH lay on these addresses
  already, by the layout alone. The lab's interfaces match what the code
  did, so both are listed entries now and the build holds them there. No
  byte changed.
- $F65D stores X and Y in $1A-$1B and is then $F661: four bytes ahead of
  it, in one unit.
- $FCB4 adds one to A4 and falls into $FCBA. MOVE and VERIFY call it in
  place of their own six bytes each: 12 bytes back, the same 53 cycles a
  byte, and MOVE now fits on $FE2C with no jump.
- $DF60 leaves 1 in the FAC, three bytes into $DF5D, which leaves 0. Both
  are now a load of Y and a jump to the conversion from a byte: 8 bytes for
  the two where $DF5D alone took 14. Registers, flags and the FAC are the
  lab's for both; 240 and 347 cycles against 244 and 351, the same 107
  apart.
- Shapes. The first byte is drawn before any test for the end, so a shape
  that begins with $00 moves up once and ends at the next $00. The carry on
  return says whether a dot was plotted. That is one flag bit, kept in the
  spare bits of the byte that holds the quarter turns: 2 bytes in $C400 and
  4 in BASIC.
- The line feed needed no change. OpenII's unmeasured choice (scroll the
  window, leave CV, put BASL on CV's row) is what the reference does in all
  eight cases, through COUT1 as well, and in the BASIC sequence after
  POKE 35,20. Five tests hold it now.

How close. Registers, flags and memory as the lab gives them for every case
in both tickets. Cycles, OpenII against the reference: $D683 43 (47), $F280
25 (25), $FCB4 40, 44 and 48 (the same), $F65D 6 more than $F661 (the
same); a line feed that scrolls 16,747 (15,141), from WNDTOP 5 12,577
(11,394), without a scroll 110 (170). Shapes are the outlier: a shape of
two $00 bytes 711 (192), two dots 1,439 (362), speedy_majong's first shape
37,327 (8,894, the lab's figure for both, on e5b5e52). From those: about
640 cycles before the first vector (the reference about 105), 70 a move
(87) and 400 a plotted dot (130): the entry's fixed work is six times the
reference's, and every dot recomputes its address from the coordinates.
On e5b5e52 the lab found the seven disks matching the reference's screens
at 10 to 40 s all the same, but a title that draws many shapes runs
visibly slower. This is now the first speed item, and it has to be paid
for in $C400, which has one byte free.

Not measured. Both answers on $DF5D and $DF60 say nothing else in zero
page changed, and neither says what $AC, the FAC's rounding byte, held
beforehand. The conversion OpenII now uses clears $AC, as a number made
from an integer should have it: the store at $EB2B rounds by that byte
(basic.corpus.004 answer 3). The tests allow that one byte and say so;
basic.corpus.021 asks.

Mutations. 35 of the new code and of the line feed, run against the new
tests and the Monitor's: 33 caught. The other two change no behaviour: a
control, and one that adds two bytes to the stack reset and costs four
cycles, within the reference's 47 (the build still packed).

Test mistakes worth keeping.

- Two XDRAWs of a shape that does not end where it began do not restore the
  page: the second starts where the first ended (basic.hires.pen.001).
  $1A-$1B must also be set again: the entry leaves it on the closing $00,
  and now that the first byte is always drawn, a second call draws from
  there.
- The stack-balance test drew "an empty shape" of one $00. With the first
  byte always drawn that runs on into whatever follows: it timed out. The
  lab hit the same thing in the contract's own setup and said so in the
  ticket's notes.
- An error message begins with a carriage return: the row before it is
  blank.

The corpus, this build against e5b5e52, development partition. 1,405 of
1,422 titles identical at 5 and 15 s. The other 17, run for 60 s on both
builds: 6 are the same by then; 8 have the same outcome and another
screen (five catalogue marquees one to three characters apart; a caret one
cell along; cia_utils, whose text is the same and whose screen hash is
not; and MindPursuit2, which breaks at $0904 on both with A one apart); 3
have another outcome:

- OilRig runs. Its BRK at $1FE3 followed the unserved $FCB4; the reference
  executes none.
- ZoomGrafix is running on both; the gap that moves round its border is
  elsewhere.
- Pegasus_2 jumps to $F9A9, which is not an entry (the isolation section
  below). On e5b5e52 the byte there was a zero operand inside the Monitor's
  G command, so it trapped as an unsupported entry; on this build another
  byte of the same routine is there and the title ends in a loop of
  register lines on a lo-res screen, which is what basic.corpus.019 answer
  4 describes for the reference. Both are accidents of the layout. Whether
  to put a break there on purpose is the owner's decision.

The marquees: BASIC's own speed is the same on both builds to a tenth of a
percent (seven small programs in the simulator, their first 65
statements), so the difference is where the boot happened to meet the
disk, not the interpreter.

Process. The lab's message that the tickets were ready was not taken as
review: the owner was asked, and the files vetted and imported were the
ones written at 21:49. The import tool's checks passed; every title named
is in the development partition; the lab's candidate run used the build at
e5b5e52 (its hashes match dist/). One sentence in basic.corpus.020 answer
5 can be read two ways (f15se's second use of $DF60 comes back "with the
same registers and FAC"); the implementation follows the 18 direct calls.

## 2026-12-13 — seventeen entries from three tickets; a packer that searches

Tickets monitor.lores.002, basic.corpus.018 and basic.corpus.019 (the
revised versions), with basic.corpus.006 answer 1 for the shape entries.
Entries 189 to 206; contracts 173 to 175 (two pending); tests 674 to 722.
The image is 30 bytes larger: 15,990 used. Free: $F800-$FFF9 55 (71
before), BASIC 67 (82), $C400 3, $C800 12.

What the tickets changed.

- Lo-res. A line entered with its start past its end plots one block and
  returns; VLINE's last row is not range-checked. PLOT and SCRN return the
  flags measured, by the row's parity. $F847 and $FBC1 are the two row
  address routines without the window's left edge, 24 bytes each, V kept;
  $F866 is SETCOL after its mask.
- Text. A carriage return that scrolls comes back with carry set. $FDF6 is
  COUT1 after its inverse mask. $F893 returns at once. $FCBA is NXTA1.
- BASIC. $D52E reads a line with the prompt in X, and $D52C is the same
  with $80: the reader is 36 bytes (44 before) and sits on both. $D898 is
  CONT after its check, $D995 and $D998 are DATA and its add, $DEC9 the
  syntax error, $DF5D zeroes the FAC, $E74C is a comma and a byte, $E7AA
  subtracts, $F5CB reads the hi-res position back from the cursor, $F601,
  $F605 and $F661 draw a shape by address.

How close. Registers, flags and cycles as the lab gives them, for every
example in the tickets, except: $DF5D takes 78 cycles (244), $F5CB 103 to
149 (92 to 138), $E74C and $E6F8 15 more than the reference each, $E7AA
within one cycle either way (a branch across a page), RND positive 3,065
to 3,471 by the seed (3,236 from the reference's). A shape costs about 500
cycles a plotted vector here; the lab's eight-vector shape took 2,354 on
the reference. That is the next speed item after HPLOT's lines, and wants
its own timing contract.

What the tests found beyond the tickets. A mutant that sent the jump at
$00 past the prompt's carriage return survived, and so did one that let
STOP and END swallow what follows them. The test written for the first
showed that the jump at $03 led to OpenII's own address for string output,
not to $DB3A as basic.start.001 answer 4 has it: fixed. The same answer's
neighbour is not fixed: USR's jump at $0A leads to $E1A8 here and to $E199
on the reference (answer 5). Serving $E199 needs the INTEVL group laid out
again, which is on the list. 56 mutants on the BASIC side and 21 on the
Monitor side: all are caught now, except three controls that change no
behaviour and two that the build refuses (a neighbour of each is caught).

Layout lessons.

- One byte. BRA became JMP in the comma routine and the unit that holds
  five entries slid off four of them: 15 bytes of jumps for one byte. A
  build that reported which entries cost a jump, and why, would have shown
  it at once; the scratch script that did is worth moving into the tool.
- A routine can sit on its entry if what precedes it in its unit moves to
  the end: the stack check went behind MAIN's unit and MAIN is $D43C.
  SCRTCH, RUNC and CLEARC sit on $D64B, $D665 and $D66C with the end-of-
  program store in line. FLASH shares NORMAL's two stores.
- A short branch between two units assembles in the measuring pass and
  fails in the placed one. Keep both ends in one unit.
- The packer had best fit, then gap filling, then a search over every unit
  in order. With 65 gaps, 86 units and 57 bytes to spare none of them
  packed, though a packing existed. `pack_tiers` searches over the largest
  units only and fills the rest: the 19th choice packs it, in 20 ms. The
  real sizes are a test case. A build that cannot pack is told so in about
  26 s (24 of them the old search).
- 67 free bytes in BASIC are not 67 usable bytes. Three more bytes in the
  wrong unit and nothing packs: the room is slivers of one to four bytes
  between pinned entries. The next entries need compaction first, and the
  compaction should remove slivers, not only bytes.

The corpus, this build against cb3b097, development partition. 1,339 of
1,422 titles identical at 5 and 15 s. Of the other 83, run for 60 s on
both: 39 the same by then; 22 the same outcome with a moving screen at
another point (the four looked at: a marquee, a spinner, a picture being
drawn); 22 another outcome. Fifteen of those get further: Apples British
Columbia, StrangeBrew, FlyingColorsIIIb, iwtoolkit, f15se, Millionaire,
WingsOutOfShadow, PersonToPerson, both Dungeon disks, both Shifty Sam
disks, fighter_command, computer_quarterback and mastertype2. Three trap
at another address of the same kind (BigMac, two Epyx disks). Pegasus_2
now stops at $F9A9, as the ticket says the reference does. OilRig gets
past its $FCBA loop, calls $FCB4, which is not served, and breaks. ZoomGrafix
and chatmau1 show other text at 60 s and were not looked into.

The lab's note on ten disks that matched the earlier survey build and fail
on cb3b097 (a map, not a ticket). Its four causes are $D683, a ROM byte one
title tests, $F280 and $F661. $F661 came with basic.corpus.006. The other
two addresses are OpenII's stack reset and FLASH, and in this build both
routines lie exactly there, because of how the listed entries around them
fall. Seven of the ten are in the development partition and all seven are
past their failure on this build. Neither address is listed: nothing holds
them there until basic.corpus.020 is answered. Two of the ten are
held-out titles, one of them the title with the byte test, so that
question is not asked and nothing was done for it.

Recorder: a jump from $0090 is BASIC's own function dispatch, and a call
into $D000-$FFFF with the language card switched in is the title's own
code. Both still show as unlisted entries (FlyingColorsIIIb's $D931, the
Pascal disks' $FF15).

## 2026-12-13 — isolation incident: two tickets read before their revision

What happened. The lab put basic.corpus.018 and basic.corpus.019 in its
ready folder. I read both to vet them before asking the owner to approve
the import. The owner then had both revised for clean-room concerns, and
I read the revisions and imported those. So the implementing side has
seen three things the reviewed tickets no longer carry:

- 018 answer 6: the reference's power-on random seed, the FAC bytes that
  follow from it and the numbers RND prints from it (constants of the
  reference's);
- 019 answer 3: the values $F893 returns and its timing for given inputs
  (a mapping through a table inside the reference);
- 019 answer 4: which instruction at $F9A9 breaks, and the register line
  the break prints.

None of it is written anywhere in this repository: not in code, tests,
contracts, documents or memory notes. None of it has been used. OpenII's
RND seed is the one the MIT BASIC source carries, in place before either
ticket. $F893 returns at once and changes nothing, which is all the
revised answer asks ("any routine there that returns serves them").
Nothing is implemented at $F9A9: the title does not run on the reference
either.

For review: the three places to look at are RND's seed (`INITAT` in
`src/basic/apple.s`), `INSRTS` in `src/monitor/monitor.s`, and the absence
of anything at $F9A9.

What changes. A ticket in the ready folder is not a reviewed ticket: the
owner's review is what makes it one, and until now I read first and asked
second. From here I ask the owner whether a new ticket has been reviewed
before opening it, and I read only the version the owner approves.

## 2026-12-13 — compaction: code laid on its entries; comparing two builds

53 jump entries cost 159 bytes. Laying a routine on its own entry address
removes the jump: lo-res (PLOT, HLINE, VLINE in one unit), hex printing
(PRBYTE falling into PRHEX and COUT), RDKEY with its hook jump, and the
whole line editor from GETLNZ to NEWOUT as one unit. 45 bytes came back
with two entries added ($E51B, $E6F8): $F800-$FFF9 has 71 free (39
before, one 39-byte hole), BASIC 77 (64 before, no gap above 6). `pin_units`
counted a jump's three bytes as freed for a covered entry that never had
room for one; the test for that is in `test_build.py`.

Speed came with it (harness cycles, reference in brackets): HLINE 1828
(1831), from 4584; VLINE 5265 (5433); PLOT 94 (98); SCRN 81 (84). The row
address routine now returns the row's low bit in carry, so PLOT picks its
nibble mask without a second shift. BASCALC is 59, from 79 (about 40).

Comparing builds on the corpus: run both on every title and compare the
outcome and the screen hashes, not this build against yesterday's journal.
1,341 of 1,422 titles were identical at 5 and 15 s; 42 of the other 81
converged by 60 s. The rest were the six catalog listers $E51B fixed,
titles whose own code enters an address we do not serve, and screens
caught at another phase of an animation. Two traps to remember:

- Returns from CHRGET in zero page into the ROM move with every layout.
  Compare only entries made by code at $0200 and above.
- An unserved address lands in whatever the layout put there, so the title
  changes behaviour with no change of ours: $F893 fell into RESET before
  and into the character writer after. 20 such addresses are in the latest
  recordings; basic.corpus.018 and .019 ask for them. $EFAE is RND
  (basic.corpus.005). It was one byte short of packing until the ONERR
  test went from 14 bytes to 9 (the carry is shifted out of the flag, or
  out of zero in direct mode); RND's unit is now pinned on $EFAE.

## 2026-12-13 — the lab's survey and root causes

The lab surveyed 1,959 images against the reference (OpenII matched 1,683
of the 1,795 the reference runs) and then compared ROM entry logs per
failure group. Most failures are entries we lack or return differently:
$ED19 for all the data disks, a dozen more that return on the reference
only, and $FC22/$FC24's Z flag, $FBFD, $E51B and the Pascal write's A on
return. My guess that Pascal's zero page turned our output inverse was
wrong: the lab's direct test of the Pascal entries showed identical
screen bytes. The reports are observations from single calls, so
basic.corpus.014 asks for each address's interface before any fix.

## 2026-12-13 — reading ROM data reads, and the reference's outcomes

record_rom_reads logs the ROM addresses that code in RAM reads as data
(addresses and counts only). The first version also caught MAME's RTS
dummy read: RTS reads the byte below the address it pulls, while the PC
is still the RTS. RTS, RTI and BRK are now skipped, by the opcode in RAM.
CM2K1 reads one ROM byte, $FB09 (our own signature), just before it goes
another way from the reference. GraForth][ and LORDCON1 copy the top 2K
of the ROM; both match the reference once a '*' on a hidden text page is
not taken for the Monitor. tests/corpus/reference.json holds basic.corpus.013's
verdicts, and the corpus report now splits failures by them. Nibble
images must be 35 tracks of 6656 bytes; the two that were not are no
longer run.

## 2026-12-13 — triage of the 148 failing titles

No failing title entered a ROM address we lack an entry for. 46 were
counted as failed boots only because our banner stayed on a text page
hidden behind a picture: a title that has switched to graphics is now
RUNNING, with its mode. That leaves 97 (172 of 269 no longer fail).
Many look like disks no IIe would boot: data disks the manifest already
flags, BRKs at $0801 from empty boot sectors, and the card's boot loop
on unreadable images. basic.corpus.013 asks the lab for each one's
reference outcome rather than assuming. What stays different becomes the
work list (seven BREAKs at $9D86; traps at $C808 and $C9C7).

## 2026-12-13 — the corpus records the display mode

"(blank text page)" was all the corpus could say about a title showing a
picture: it read only the text page. The probe now adds bit 7 of
$C01A-$C01F (TEXT, MIXED, PAGE2, HIRES, ALTCHAR, 80COL) to each snapshot.
It never reads $C010, which clears the keyboard strobe, and drops the
floating-bus bits. MAME's video device exposes no save items to Lua, so
the status reads were the way in. A MAME test types HGR, then TEXT and a
PRINT, to show the mode follows and no key is lost. The first tests let
two mutants through (both parse cases set MIXED and PAGE2 together; no
mixed screen had text above its window), so they were tightened. With it,
f15se, both Mind Probers and DARKHORN show hi-res page 1 at 15 s, as the
reference does.

## 2026-12-13 — $EC4A, missed in the 008 round

basic.corpus.001 answer 3 had $EC4A (the number reader), and 008 named it
among its 13 addresses, but only twelve entries went in. In our build
$EC4A was inside a string routine, so five titles' calls ran the wrong
code. basic.corpus.012's entry log showed it, by comparing its targets
with abi/entries.json. FIN starts its own unit right after INT's, so
pinning it on $EC4A cost no bytes. Lesson: when a contract lists N
addresses, check that N entries exist before closing the round.

## 2026-12-12 — basic.corpus.010: $DEE9, $EBF2, $DA6B

All three were already on their addresses after the earlier alignment
work: the integer-variable fetch in EVAL ($DEE9), QINT ($EBF2), and the
integer store past its ROUND/AYINT ($DA6B). They needed only labels, and
the image is byte for byte the same. Wrong targets cannot show the tests
fail, because the build then fails on space, so the mutation checks
changed code of the same size instead. One measured case is not pinned: -70000 gave
-70001 on the reference, with $AC on entry unrecorded. Our negation takes
$AC in, so the result depends on it. basic.corpus.011 asks, rather than
guessing from what INT needs.
basic.corpus.011: $AC counts as a fraction for a negative FAC (nonzero
gives -70001, $00 gives -70000). The 010 measurements had $AC $55. OpenII
matched every case unchanged; the tests now pin $AC in and out and the
zero path (X and $AC kept).

## 2026-12-12 — basic.corpus.009: $F114

Seven corpus titles rewrite CHRGET from $00BB on, ending it with JMP $F114,
where the reference classifies the character and returns. The lab kept
the titles' bytes and sent only the behaviour. OpenII already had that
code: the CHRGET template BASIC copies at cold start (INITAT). A jump
entry to its CMP #$3A places the template so that the CMP falls on $F114,
for no bytes. The template's LDA placeholder now names the $20 operand of
its own CMP #$20. Entered with a space, the ROM copy then loops with
TXTPTR running on, as the reference's does. In RAM, BASIC sets TXTPTR
before any use. (A mutation back to $EA60 passed: $EA60 holds a JSR
opcode, $20, in our ROM. So the test uses a byte that is not a space.)
basic.corpus.010 asks about $DEE9 (MatheMagic) and $DA6B and $EBF2
(f15se), which these titles enter next.
$FF00 (the Monitor through its register display) is deferred: it lies
inside READ, and no title uses it on the reference.

## 2026-12-12 — basic.corpus.008: twelve more, and what stops four titles

basic.corpus.009 asks what the reference does at $F114 and $FF00, and
whether the titles' $00C6 patch happens on the reference too.

Replaying the lab's measured states (answer 3) on OpenII showed our $E2F2,
$E752, $E6FE and $E77E behave as the reference. The '?OUT OF MEMORY ERROR
IN 0' in AnAppleADay1 and MindProberA has a different cause: the entry
log shows a JMP at $00C6, inside CHRGET, to $F114. Our code never writes
there, so the title does. On OpenII $F114 is the middle of the array-size
multiply, which can raise that error. The reference must have something
CHRGET-compatible there. A same-size BRK probe at OMERR (layout unchanged,
not committed) confirmed the error goes through OMERR with X = $20.

All twelve answered entries fit, and the image shrank (15998 to 15985
bytes). Most went in by putting our routines at the reference's spacing,
so one placement covers several entries:
- SIGN, FCOMP, FCOMPY and INT on $EB82, $EBB2, $EBB8 and $EC23, with 2
  spare bytes and a BRA made a JMP;
- FADD and FADDL on $E7BE and $E7C1, with FADDL's LDA moved into FADD;
- GIVAYF and SNGFLT, 2 spare bytes; CONINT, CONINB and GETADR, 5 bytes;
  FRMEVL and QOPSGN, 2 bytes;
- CHKCOM on $DEBE, two bytes before SYNCHR on $DEC0. The build's first
  pass no longer emits a JMP for a jump entry with less than three bytes
  of room; if pinning does not serve it, pass 2's JMP overruns as before.
NORMAL and INVERSE now share $F273/$F277's code. $F818 and $F831 are RTS,
$FC20 is DEC CV into VTAB, and $DB57 is LDA #$20 and a BIT skip into OUTDO.

## 2026-12-12 — basic.corpus.007: $FF65, $F390, $DE59, $E77E

$FF65 is the Monitor with a bell (CLD, JSR BELL, into MON at $FF69).
$DE59 and $E77E were already in our code: the evaluator's tail
(EOR FACSGN, STA ARISGN, LDA FACEXP) and POKE's store. Both are placed by
label; POKE now loads Y with 0, as the lab measured. $F390 is GR. The
reference's GR differs from ours in ways typing GR also shows: the
switches go $C056, $C053, $C050, $C053, with no $C054. It also sets
WNDBTM to 24, CH to 0, V2 to 39 and $2E to $F0. GRS now does all of that,
for 12 bytes. $2E gets a third name in defs.s (GRMASK) for this use.

After these four, those titles stop with '?OUT OF MEMORY ERROR IN 0'
instead, each having entered $E6FE, $E752 and $E2F2 once. basic.corpus.008
asks for the state at those entries, so the inputs can be replayed on
OpenII. The four '?OUT OF DATA' titles reach ordinary screens on the reference.
Their paths name addresses no contract has asked about yet ($F1D8, $F259,
$F7EA, $DB57, $D553, $E646 and others): the next contract's questions.

## 2026-12-12 — room without dropping anything: placing units by label

The owner ruled out dropping cassette support for room: OpenII is a
complete enhanced IIe ROM, and the reference fits it all in 16K. The room
came from the build instead. pin_units now places a unit wherever a jump
entry's target falls on the entry, not only when the target begins the
unit. Any other entry whose target then falls on its own address needs no
JMP either. check_image refuses a jump entry that is neither a JMP to its
target nor the target itself. Our MS-derived arithmetic often has the
reference's spacing, so one placement often covers several entries.
MUL10, FDIV and FDIVT fall on $EA39, $EA66 and $EA69 once DIV10's BRA
becomes a JMP (one byte). Cutting units after exits in apple.s and hires.s
(35 cuts with no branch across them) helps the packer fill small gaps.
None were possible in basic.s or math.s, where the label after an exit is
nearly always a branch target. All twelve held basic.corpus.006 entries
went in, at 15972 bytes used against 16024 before them. SLOTBOOT's table
is now indexed by Y: `CMP SLOTSIG-$FD,X` named an address below $F800 as
soon as SLOTSIG moved low.

The free space left is mostly in pieces between fixed entries ($F800-$FFF9:
70 bytes, but no gap over 8), so 'bytes free' overstates the room.

## 2026-12-12 — basic.corpus.006: four of ComputerCrosswords' addresses

ComputerCrosswords uses about 18 more BASIC addresses: the arithmetic,
compare, round and INT, plus ROT=, SCALE= and the shape routines. Only
four fit beside GEMSTON1's $FBFC (an RTS): $EBB2 (FCOMP), the title's
most-called, and $E9E3/$E9E9. Those two are CONUPK's start falling into a
call to its body, then LDA ARGEXP, because the lab measured A = ARG's
exponent where CONUPK leaves FAC's. With HSTEPY moved to $F800, every
other entry stopped BASIC's area packing, even one 3-byte jump. The rest
are answered and tested but held back. Labels for them are in place:
FADDL ($E7C1), MOVMFI ($EB32), FCOMPY ($EBB8), ROTSX, SCALESX.

The title would not run on those alone anyway. Its shape entries ($F730,
$F605, $F661) keep the shape pointer at $1A-$1B and take the rotation in
A; OpenII's DRAW does neither, and only turns in quarters. The $F800 page
packs only with about 50 bytes free, oddly, so it can't take much more.
The next step needs a larger recovery in BASIC.

basic.corpus.007 asks about hackchal's $FF65 and $F390; DARKHORN's,
MatheMagic's and tasc-compiler's $DE59 and $E77E (they now trap there,
where the last layout left them at BASIC's prompt); and the path of the
titles that stop with '?OUT OF DATA ERROR IN 0'. On the corpus, 111 of
the 269 failing titles no longer fail (113 before). Both MindProber disks
improved; those three and f15se got worse, all through unimplemented
addresses.

## 2026-12-12 — basic.corpus.005: $D566, $D823; $FE8B

$D566 is `JSR RUNC` then `JMP NEWSTT`. RUNC's STKINI resets S to $F8 and
keeps only the return address, so the program runs as after a typed RUN,
and the caller's stack is gone, as measured. $D823 is NEWSTT. It can't be
placed there, because FOR's NXTCON falls into it; it is a JMP right after
$D820's.

$FE8B, answered in basic.corpus.001 and never implemented, sets KSW for
slot A. SETKBD ($FE89) was a 3-byte JMP running over it. It is now
`LDA #0` falling into $FE8B, as SETVID falls into OUTPORT. $FE8B sends
slot 0 to SETKBD_I, which keeps the contract's returns, and other slots
into OUTPORT's $Cn00 path with X = KSWL.

The reference's note asks the owner about a further point: under BASIC's
statements its stack holds $D822, and ALT2's RAM routine returns through
that word. On OpenII the word is GONEGO's own return address, which also
goes on with the next statement. Pushing $D822 itself would need the
statement loop rebuilt around $D823.

This layout broke four titles that call $E6FE: AnAppleADay1, MatheMagic,
MindProberA and mindprober2. basic.corpus.001 answered it as CONINT after
its POSINT, but it was never implemented; earlier layouts put something
harmless there. It is now a jump to that point (CONINB).

## 2026-12-12 — space: routines placed at their entries

Tightening BASIC's code had little to give. Only two JMPs in $D000-$F7FF
are within branch range: the port already made the rest BRA. A search for
identical instruction tails found one 3-byte merge. The 65C02 idioms left
add up to about 20 bytes.

The waste was in the jump entries: 87 of them, each a 3-byte JMP at a
fixed address that also splits the free space around it. pin_units (build)
now places a target's unit at its entry, in place of the JMP, when the
target is the unit's first label and the unit fits in free bytes there. 21
entries qualify (8 in BASIC's area), freeing 63 bytes (16,045 to 15,982
used), and $EB2B, $E7BE and $D3C3 then pack. The layout shows those
entries as "placed". An entry's own path is a JMP shorter, 3 cycles
faster; every test and contract still passes.

More can come from making targets begin their units, as FADD5 could move
after FADDC's RTS. That is next if room runs out again.

On the corpus: 56 of the 269 failing titles no longer fail (57 before).
hackchal got better. ComputerCrosswords gets past $EB2B and $E7BE and
stops at $E199, one of six new addresses it enters, now asked with
GEMSTON1's $FBFC in basic.corpus.006. f15se and GEMSTON1 break in RAM, as
they have on other layouts.

## 2026-12-12 — basic.corpus.004: $FC70, and the image is full

$FC70 scrolls the text window up a row. It is SCROLL itself, placed at
$FC70 as an inline entry and changed to keep X and return A = BASL, as
measured. A 3-byte jump to a wrapper cost more room than that.

$EB2B (MOVMF), $E7BE (FADD) and $D3C3 (BLTU's copy loop) are answered and
tested, but not in this commit. Three more 3-byte jumps leave BASIC's
$D000-$F7FF unable to pack: 16,049 of the 16,128 bytes in $C100-$FFFF
were in use, and the free space is in pieces too small for the units. No
arrangement was found by the build's search, a randomized subset-sum fill
of 60,000 orders, or an exact search cut off after 51 million nodes.
Moving BASIC code into $F800 then left that pack unable to pack instead.

To make room: the Monitor's I, N and ctrl-E now run in the internal ROM.
CXCMD's table covers indices up to ctrl-K, so the special test for ctrl-P
and ctrl-K went, and the dead HCLRC (the old HGR clear) paid for the rest.
M and V stay in $F800: with the internal ROM switched in, they would read
it instead of a card's ROM at $C100-$CFFF. G stays too, because the user's
program must run with the slots as they were. Next: a space-recovery pass
on BASIC, before basic.corpus.005's $D566 and $D823, which need 6 more
bytes there.

## 2026-12-12 — basic.corpus.003: $D66C, $DB5A, $FBE2

$D66C is `CLEARC`: the variables cleared and the program kept, returning to
whatever is on top of the stack with S $F8. The SSI titles jump to it with
their own return address on top, so it returns for them. $DB5A is
`LDA #$3F`, two bytes falling into $DB5C's OUTDO, which sets bit 7. $FBE2
is `BELL1`'s body. The contract's assertion was a bare return; the
reference prints one blank row and waits.

On the corpus, 117 of the 269 failing titles no longer fail (52 before),
and none got worse. But the 61 former SSI stops are not working yet. The
classifier passes them because they show a blank text page at 15 seconds;
at 60 seconds they are at BASIC's prompt instead of their menus. They jump
to $D566 next. basic.corpus.005 asks for that address and for the titles'
whole path from boot to the menu, to end the one-address-per-round loop.

## 2026-12-12 — the hi-res clears, HGR through them, and $EAF9, $DB02, $FD18

$F3E2 and $F3D8 read exactly the switches the manual gives for HGR and HGR2
and then clear page $20 or $40. $F3E2's reads and its `HPAG := $20` take
exactly the 16 bytes before $F3F2, so the entry runs straight into $F3F2.
The clear could not reuse `HFILLE`, which goes through `HCALLX`, touching
switches the ticket says $F3F2 leaves alone, and does not set $1B. It is
new code, `HCLRZ`, with a pointer at $1A-$1B. $1A is not in the ticket, so
basic.corpus.004 asks about it. HGR and HGR2 now dispatch to the two
entries. That freed about 38 bytes of their old code, and the old order,
clearing first so the old picture never showed, gave way to the measured
routine's. Whether the reference's statements behave the same is
basic.corpus.004's second question.

Room was the work. Pack 1 ended 12 bytes over, so `HCLRZ` (zero page only)
went to pack 0, and then pack 0 would not pack with 36 bytes free. It has
six 7-byte gaps and a dozen of 10-12, against a few units that small. No
fill variant solved it (gap order and unit order, both ways, plus a
leftover-first repair). Ten free unit splits did: points after an RTS,
JMP or BRA that no branch crosses, found by a script. One the script
passed broke a BRA. `MSKIP` and `XSPC` went back to the internal ROM.
Several build-check tests anchored on `HGRS`; they now edit `HCLRZ`,
since pack 1 can no longer absorb even a three-byte insertion. That is
the number to watch: pack 1 has about 12 bytes free.

The corpus rerun showed MECC Writer had broken: it calls $E5FD, which the
lab had answered but OpenII never implemented, and the code that happened
to be there had moved. $E5FD is `FRESTR`. Adding even its three bytes broke
pack 1. The way out was a better layout, not more room. In $F3E2,
`HPAG := $20` can come before the last two switch reads, since a
zero-page write is not a switch access. Then $F3D8's ten bytes hold its
two reads, `LDA #$40` and a `BRA` into $F3E2's tail, and `HGR2T`'s 13
bytes are gone. Every rebuild moves code, so titles that ran on whatever
OpenII had at an unimplemented address can break with no code change of
their own. ShiftySam is one ($FC70); it is a question in basic.corpus.004.
The same rerun showed ManagingForSuccess 1-3 and video_vegas broken the same
way, through $E484, which the lab had also answered. It is `GARBA2`, the
collector's returning part; `GARBAG` is the out-of-space retry, which pulls
from the stack.

## 2026-12-12 — $DD67, $E105, the $FB3C variants, and a packer that fills small gaps

These entries reuse code that was already there. $DD67 is `FRMNUM`: CHKNUM's
`BIT VALTYP` gives exactly the flags the lab measured. $E105 is the
subscript conversion entered after its CHRGET (a new label, `INTEVL`). The
lab's "a missing variable is not created" already held, since evaluation
never creates one. $FB33 and $F399 enter `INIT` part-way, after its first
step and after its first two (`INITLR`, `INITP1`). $FB36's ten accesses
are new code, `settx36.s`, that ends at `INITP1`. The simulator keeps
switch state but not the order of accesses, so its tests check the end
state, and a test needs `bus.read` to make an access, as before.

Pack 0 then would not pack, with 64 bytes free. Best fit, largest first,
strands small units beside the many small gaps the fixed entries leave
around $FB2F-$FB40, $FBC1 and $FC1A. The backtracking search found nothing
in 20 million steps. Splitting units by hand moved the failure from unit
to unit. Moving `MSKIP` and `XSPC` out made it worse, because they were the
small units filling those gaps. The fix is a second strategy, `pack_fill`:
take the gaps smallest first and fill each as full as the units left allow
(a subset sum). It packs both packs at once. The search stays as a last
resort, and the tests show a case for each of the three strategies.

## 2026-12-12 — $DD6C, the Monitor group, and basic.corpus.003

$DD6C (basic.corpus.002) is BASIC's string check, `CHKSTR`. The lab's
flags and its 17 cycles match it exactly. The same ticket corrected
$E752 for negative fractions, which round down (-1.7 to -2). Our
conversion already did that, since it adds 65536 before truncating. But it
let -65536 through as 0, so the size check now comes before the sign. That
order also saved bytes, and POKE, PEEK and CALL share the change, which
fits the manual's range of -65535 to 65535.

The SSI titles then go one step further again: 58 jump to $D66C and stop
at ?ILLEGAL QUANTITY ERROR. ANTIETA2 stops at FILE NOT FOUND, as on the
reference. $D66C is a stub and basic.corpus.003. Each answer so far has
uncovered the next address, which the lab could not have logged because
no contract listed it. Asking what the titles show after it (question 5)
gives a target to check against.

The Monitor group: $FBC1 is `BASCALC`, $FC1A `UPLINE`, and $FB3C `SETTXT`
after its switch read (a new label, `FULLWND`). $FB72 is the tail of
`SETPWRC`, so SETPWRC became three inline bytes falling into it, which is
smaller than a separate jump. Testing "no soft switch" exposed that
`Machine.peek` has no side effects; a switch access in a test needs
`bus.read`.

## 2026-12-12 — the SSI group from basic.corpus.001

The ticket answered all 16 addresses and 16 of the 23 minor ones. The
first five implemented are the ones the SSI wargames call at boot: $DD7B
(evaluate), $D64B (new), $DEC0 and $DEBE (check a character, a comma) and
$E752 (FAC to 16 bits). Four are jumps to routines BASIC already had; $DEBE
is two bytes, `LDA #$2C`, falling into $DEC0. Merlin32 will not take
`#","` as an operand. Twelve bytes in all, and BASIC still packed.

The tests (`tests/firmware/test_corpus_entries.py`) are the ticket's
examples. Each wrong target caught but one: `GETAD1` for `GETADR` agrees on
every value the ticket gave, because two's complement already maps -n to
65536-n. The inputs where they differ (negative fractions, -65536) are
questions in basic.corpus.002, not guesses.

The contract's assertion was wrong: the reference's bare call does not
return. Typed as `CALL 56699`, the expression is empty and the reference
gives ?SYNTAX ERROR. The contract asserts only the outcome, since the
lab's notes give the message but not the exact lines printed.

Unblocked, the SSI titles go one step further and call $DD6C, which the
lab had not logged because the contract did not list it. It is now a stub
and a question (basic.corpus.002), as $DD7B was.

## 2026-12-12 — lab questions from the corpus (basic.corpus.001)

The contract asks what the reference does at the 16 undocumented ROM
addresses that 3 or more failing titles enter from RAM. The 23 entered by
fewer titles are listed as lower priority. Its runnable entry is one stub,
`BAS_DD7B`, the address 63 titles call. The SSI titles now stop with a named
trap instead of `?OVERFLOW ERROR`.

Sixteen stubs did not fit. Twelve fall in BASIC's span, 24 bytes against 18
free, and the fixed points broke packing even after `TIO` (29 bytes, run
only under HCALLX) moved to $C100, which it fills exactly. CLAUDE.md allows
a question or a verify entry, so the other 15 are questions. Each will need
room once the lab says what it must do.

## 2026-12-12 — the corpus at scale: first development run

**Scanner.** The owner's corpus folder held 115 plain images. Most of the
rest were compressed: about 1,400 `.dsk.gz` and similar, and about 700
images in zips. The scanner now reads gzip and zip archives, opening only
disk-image names (a test spies on the zip reader to check this). It goes
by a file's first bytes, not its name: 14 "gz" files were zips and 5 were
plain images. It skips Mac metadata folders: 384 AppleDouble sidecars in
`.AppleDouble` had looked like 293 damaged archives. Result: 1,855 unique
images and 1,792 runnable on Disk II. Not read: 108 ShrinkIt archives (no
standard-library reader) and 10 damaged archives.

**Held-out partition.** One title in five, by a hash of its normalised name
(so a title's disks and versions agree), is held out: 368 runnable images.
`run` skips it; `run --held-out` runs it alone, for validation only.

**Throughput.** One 15-second boot takes 1.5-2 s of wall time. With 8 jobs
the 1,424 development images took 6 minutes. A rerun can skip finished
images with `--resume`, keyed to the ROM hash.

**Candidate outcomes** (no reference runs, so no verdict):

| Outcome | Images |
|---|---|
| A screen of the disk's own | 1,153 |
| The banner only | 95 |
| `?OVERFLOW ERROR` within 3 s | 62 |
| BRK in RAM | 79 |
| Trap at an undocumented ROM address | 25 |
| Monitor | 6 |
| Harness error | 2 |

The overflow cluster is 60 identical screens, nearly all SSI titles on
non-DOS disks: probably one loader calling BASIC's ROM at an address OpenII
does not keep. Most of the BRK clusters ($9792, $9D86, $BCF2, $9922) are in
DOS 3.3's memory. The traps are at $E752 (7 titles), $FB3C (5), $FB36 (3),
$FF65, $FD18, $E700 and $C801 (2 each). What the reference does at each is
a lab question.

**ROM entries.** The probe's new `record_entries` step records every
transfer of control from RAM into the candidate ROM, by target, caller and
kind. Kinds come from the caller's opcode: call, jump, return, BRK or other.
- A read counts as an instruction fetch when its address equals the CPU's
  PC. Measured first: operand and dummy reads carry the instruction's own PC.
- MAME exposes no banking state to scripts. So whether a fetch came from the
  candidate ROM, and not from language-card RAM or a card, is decided inside
  MAME by comparing bytes; only the verdict leaves.
- The first corpus pass found a recorder bug. Recording starts while the
  CPU is inside ROM, so 263 titles showed a "BRK" from $0000 into WAIT.
  A test assertion now catches it.

`corpus.py run --failed --entries` reran the 269 failing development images
in about 3 minutes:
- 130 called or jumped into ROM at addresses OpenII does not document, 39
  addresses in all. The 16 called by 3 or more titles cover 125 of the 130.
- All 64 error-message images call $DD7B and $D64B: the SSI cluster.
- The other failures (78 banner-only boots and 52 BRKs with no such call)
  have other causes.

What the reference does at those addresses is a lab question, as for DOS's
hooks.

## 2026-12-12 — STORE and RECALL of a missing array (basic.tape.002)

The lab measured what OpenII had guessed: a name with no array (even with
a simple variable of that name, or a `%` or `$` name) is ?OUT OF DATA
ERROR, code 42, before any tape I/O; nothing is made, and ONERR takes it.
OpenII had reported ?OUT OF MEMORY. The fix is two bytes in TFIND, and five
tests failed before it. The ticket's "$DE stays $00" is MAME's power-on RAM:
the simulator's reads 76, and neither firmware sets it in direct mode, so
the test checks only that it does not change.

## 2026-12-12 — the mini-assembler, and room for it

**'!'.** Written from monitor.miniasm.001's answers alone. One pass over the
256 opcodes reuses L's decoder (INSDSC) and its tables; two small tables
were added: each form's prefix (OPPRE) and the start of its suffix text
(OPSUF). The first opcode whose mnemonic, form and size fit wins, so a value
below $100 takes the zero-page form. The code is 295 bytes, in $C800.
Thirteen mutations were run against its eight tests. Two survived, both at
the edges of a branch's reach (+127, and a target one past the branch,
where the low byte borrows), and a reach test now catches them.

**Room.** The mini-assembler needed about 300 bytes, with every region
nearly full. The space came from:
- Rewrites, behaviour and register outputs kept:
  - HOME sets the cursor and falls into CLREOP;
  - GBCALC and HPOSN build the odd-row $80 with ROR;
  - SLOTBOOT checks the slot signature from a table;
  - HIMEM: and LOMEM: compare GETADR's registers directly;
  - the lo-res statements share four "byte below 40 or 48" entries;
  - the shape loop handles all three sections with one path;
  - each shape step's direction is computed, not branched on.
- Small shared routines moved into F8 (XNEWOUT, XSPC, MSKIP).
- Six-byte command handlers split into their own units: the packer then
  fills F8's small gaps, which had blocked it more often than missing bytes.
- Whole modules moved: cassin.s to the $C3 page, search.s and cxcall.s
  to $C400, and tapeio.s into BASIC's ROM. tapeio.s runs only under HCALLX,
  so the internal ROM stays in sight for its calls.

One saving was wrong, and the tests caught it. Inlining AUXRD into BRK80's
copy loop brought its `:main` label into a scope that already had one.
Merlin32 said nothing and sent the loop's branch to the handler's start, so
every BRK hung (nine tests timed out). `lint_sources` now refuses a local
label defined twice in one scope; a self-test shows it fails.

MGETNUM did not fit in F8: its 36 bytes left a 15-byte unit with no gap,
so it stayed in the $C3 page. Image now 15,946 bytes used. Free bytes per
place:

| Place | Free |
|---|---|
| F8 | 83 |
| BASIC | 20 |
| $C3 page | 18 |
| $C800 | 24 |
| $C100 | 29 |
| $C400 | 7 |

## 2026-12-12 — Monitor S, BASIC's tape statements, the ROM full

**S.** monitor.cmd.s.001 imported with monitor.miniasm.001 and
basic.tape.001. S is in the $C800 ROM with an 8-byte $F800 stub; its four
tests each failed under a mutation.

**Tape.** SAVE, LOAD, STORE, RECALL and SHLOAD now write and read the
reference's measured layout, so a tape from a real machine loads. The work
is in the internal ROM (tape.s, tapeio.s), and BASIC keeps only the entries
and the array lookup (TFIND). TFIND reads the name by letting PTRGET return
through the evaluator's tail (ISVRET), so a name that is not yet used does
not become a variable. Two shared paths now switch the slots' ROMs back in
first: ERROR (an error raised in the internal ROM) and FINI (where LOAD
ends). A run-only flag ($D6 bit 7) runs the program at any typed line. The
first test run showed $D6 must be cleared at cold start: the simulator's
power-on RAM left bit 7 set, and every line ran the empty program. A STORE
or RECALL of an array that does not exist is not measured. OpenII reports
?OUT OF MEMORY, which needs a lab question.

**Room.** The tape needed about 320 bytes against 320 free in the whole
image, scattered. Rewriting MS BASIC's 6502 code in 65C02 forms that are no
slower found 86 bytes: JMP→BRA within a unit (24), LDA/LDX #0 + store →
STZ (30), TXA/PHA and PLA/TAY pairs → PHX/PLY (20), and LDY #0 before a
(zp),Y that leaves Y dead → (zp) (14). One rewrite was wrong. DATA enters
REMN through a `DB $2C` that skips REMN's 2-byte `LDX #0`, and as STZ the
skip swallowed the store itself. Three tests caught it, and the rewrite was
reverted. The internal ROM's peephole found 8 more bytes, and two small
tables moved out of $C100-$C2FF (XSPC to moncx.s, INSCODE back beside
INSDSC). The image is now 16,024 bytes used. Each internal region has 2-4
bytes left, and BASIC's gaps are nearly full. The mini-assembler, drafted at
398 bytes, has no room.

## 2026-12-09 — M5 (in progress): corpus, hi-res, packing

**Scope.** The spec's M5 is corpus fixes, held-out validation and physical
hardware. Only the first can happen in this workspace: held-out validation
needs the lab's reference runs, and hardware is the owner's.

**Corpus.** Reading DOS 3.3's RAM in a candidate run (RAM only) showed why
four titles stop at $D4F2: DOS keeps a table of BASIC addresses
($9D56-$9D6B) and calls nine more directly, 14 undocumented internal BASIC
addresses in all. The owner chose the strict route: each is a `verify` stub
(`BAS_xxxx`) with contract `basic.dos.001`, and what each must do comes only
from the lab, not from reading DOS's code or third-party books. The titles
now stop with a named report instead of running into a math table.

**Placement.** The 14 fixed stubs fragmented BASIC's span until source-order
packing failed, so BASIC now packs largest first, best fit, over three spans
(E000-F7FF, D000-DFFF, and the Monitor's leftovers in F800-FFF9). Changing the
order exposed three bare labels at unit ends that had silently relied on
source order (one sent INPUT's numeric path into ATNCON); the build now
refuses them. With hi-res added the ROM was 95 bytes short across 46 gaps:
the drawing core moved to the internal $C400-$C7FF ROM, called with
INTCXROM switched in and restored (`HCALLX`), and BASIC's spans keep the
parsing and error paths. Image 13,696 bytes used.

**Hi-res.** HGR, HGR2, HCOLOR=, HPLOT (with TO chains), DRAW, XDRAW, ROT=,
SCALE=, written from AS pp.87-99 and TRM87's display map. Tests compare the
screen with an independent Python model of the manual's rules, including
the manual's example shape table at four rotations and three scales; a smoke
scenario checks the same on MAME. 11 of the 12 hi-res tests passed on the
first run; the twelfth found that TEXT did not return from page 2.

**Manual examples.** About 70 printed results from the Applesoft manual
became tests. Two real differences: Microsoft returns "" for LEFT$/RIGHT$
with a count of 0 and MID$ with a length of 0, where the manual says ILLEGAL
QUANTITY (fixed, marked OpenII:); and PRINT 11.11111145 shows 11.1111114,
the manual 11.1111115. Both of the manual's p.32 inputs store the same
value, so the reference must convert or round differently from Microsoft
1.1's FOUT (the port's MUL10 matches the source line for line): an expected
failure and a lab question, not a guess. One "failure" was the manual's OCR
(COS(2) is -.416146836, not -.415...).

**Ten more tickets, and DOS 3.3's BASIC addresses.** All passed the
importer; four contracts then failed against the reference, and the answers
changed more: true is 1 and NOT/AND/OR are logical (Microsoft's -1 and
bitwise operators were wrong for this BASIC); an error starts with a CR even
at column 0 and rings the bell before " IN n"; every prompt starts with a CR;
LIST spaces every keyword, operators included, and breaks its own lines at
column 33; the comma rule follows the width; SPEED is 256-n at $F1, and its
delay now matches the reference's cycle counts within 1% at eight values;
ONERR keeps its line at $F6 and skips the rest of its line, and a typed line
ends it; cold start leaves $3F5 alone. The manual's 11.1111115 is not what
the reference prints either: the expected failure became a passing test.

The DOS ticket settled the 14 stubs: six addresses are real (cold start,
prompt, after-load fix-up, run-state reset, run from TXTPTR, error hand-off)
and are now thin jumps into packed code; the rest were byte patterns in DOS's
text and tables, or Integer BASIC's, and are gone. One interface fact is a
stack budget: when DOS runs a program, its return address sits at
$1F1-$1F2, and BASIC may push only 6 bytes between the stack reset and the
prompt's first CR reaching DOS's hook. OpenII's OUTDO called the SPEED delay
before the character, 9 bytes deep; it now delays after. A test plants the
address and checks it survives. Where answers disagreed (LIST's SCRN( example
against its own wrap rule; "a CR then the prompt's CR" against "one blank
row"), the observed count won and new pending contracts ask the lab.

Corpus afterwards (candidate only): the four SNES-adapter titles that
stopped at the $D4F2 stub now run, Robotron to its title text and Tetris
through a CATALOG. SNES_GAMEPORT and SNES_MAX end at a prompt with DOS's
hooks gone (CSW/KSW back at $FDF0/$FD1B, MEMSIZ already lowered to $9600):
asked of the lab (basic.dos.002) before guessing.

**Integer BASIC runs ($FD75, monitor.fd75.getln.001).** A candidate-only
MAME run of the owner's DOS 3.3 System Master (a private copy; the original
unchanged) booted, and INT reached Integer BASIC's '>' prompt, then stopped
in the new $FD75 stub: Integer BASIC reads its lines there. The owner
described $FD75 (line input from buffer index X, no prompt; A = $8D and X
at the Return) and asked for it ahead of the lab's measurement, so it is
GETLN1's read loop entered at X (GETLNX), verify still true. The rerun then
matched the lab's reference run step for step: 10 PRINT 2+3, RUN (5,
*** NO END ERR), LIST, CALL -151, 3D0G, PRINT 7. The card's $F800-$FFFF in
that run was OpenII's own ROM, copied there by DOS.

The lab then measured $FD75 (monitor.fd75.getln.001). The owner's
description held; the rest of the line editing differs from OpenII's shared
GETLN loop: controls are echoed, left arrow at index 0 cancels with no
backslash, ctrl-X echoes $98 first, right arrow stores bit 7 clear, the bell
starts at $F8, and Y = $28 with N, Z and C clear on return. Whether GETLN
itself shares this is asked in monitor.getln.edit.001 before the shared
loop changes; until then the contract fails on Y and P.

The lab's answer (monitor.getln.edit.001): GETLN and GETLN1 share every
item; Return clears the rest of the row; Y is the window's width in 40
columns (and $28 in 80, which OpenII does not match), with $35 the same.
The shared loop now stores every key first, echoes controls, and ends
through CROUT1 with N, Z and C clear. Three old line-input tests had
encoded OpenII's earlier unmeasured choices (backslash on left arrow at 0,
bit 7 kept by right arrow, the bell from $F0) and were changed to the
measurements.

$F53A (owner: the hi-res line-drawing entry) was missing: a call there ran
into packed BASIC code. OA2FS does not list it, so it is a verify stub with
contract basic.hires.f53a.001 asking the lab for its interface.

The lab answered: A/X are the end point's x, Y its y; the line runs from
the plotting position exactly as HPLOT TO does, in the colour in $1C (the
last dot's, or HCOLOR's after $F411), and returns X = 0, Y = $E5, Z set.
137 machine-code files in the corpus call it. $F53A is HPLOT TO's line
entered with that end point; HLINEC turns $1C back into a colour byte
(HCOLADJ is its own inverse). The ticket was measured from the cold-start
state, where the line starts above $C000 and runs 5.35 million cycles;
the contract now sets a start at 10,10 on page 1, as the observed X and
$E0-$E2 do not depend on it.

The lab's 46-disk rerun (basic.disks.002) on a4cd40f was clean.

**A contract for every entry (owner request 2026-12-11).** 70 pending
contracts, `<area>.<entry>.entry.001`: one for each code entry in
abi/entries.json without a contract of its own (67) and for the three
stubs (SETGR, WRITE, READ). Data entries ($FB09, $FBB3, $FBC0, $C30B) have
none: measuring them would mean asking for ROM bytes. Asserts are minimal
(returns, or back at a prompt); the questions ask for registers, memory
and switches written, output and cycles, so the imported observations
carry the checks. Entries inside BASIC run from BASIC: a stub typed at
$0300 in the Monitor sets the registers, JSRs the entry and stores A, X, Y
and P at $0380-$0383, then one direct-mode line CALLs it and prints them.
A POKE loop would not do: the harness takes a program's 65th keyboard
poll (ISCNTC, once a statement) as waiting for a key. On OpenII now,
$D820 CALLed from a program gives ?SYNTAX ERROR; the lab will say what
the reference does.

The lab measured all 70. Imported: 66. Held back: monitor.init,
monitor.settxt and monitor.setgr (their observed run at $0022 packs $22,
$23, $25 and $28 together; the lab is reissuing them) and monitor.read
(READ never returns without cassette input, so nothing is observed; it
stays pending with its answers). $D820's ?SYNTAX ERROR is the
reference's too. 30 fail on OpenII: flags on return (13 entries),
registers on return (10), the carriage return VERIFY and BRK print
first, the cursor at the bottom row after OLDRST, COLOR left $00 by
CLRSCR/CLRTOP, $3E cleared by SETKBD, SETVID and OLDRST, and the
80-column firmware's screen-hole bytes.

First round, the visible behaviour: VERIFY and BRK print their carriage
return also at column 0, so a Monitor V or a BRK after G leaves a blank
row first; BRK rings a bell after the registers; SETTXT (so INIT, TEXT,
reset and OLDRST) puts the cursor on row 23, and OLDRST then prints a bell
and a carriage return before the prompt; CLRSCR/CLRTOP leave COLOR 0;
SETVID is LDA #0 falling into OUTPORT, and SETKBD shares its ending, so
both clear $3E and return X = the hook's address, Y/A = the routine, Z
set. Three tests that held the earlier unmeasured choices (SETVID keeping
X and Y, no blank row before V's and BRK's lines) now hold the
measurements. 24 still fail.

Second round, registers and flags, where one rule fits the measurements:
COUT1 reloads Y last, so N and Z come from the caller's Y and C from the
character's path (clear when printed or a return, set by the bell); that
fixed PRHEX, PRNTYX, CROUT1, BELL, PRERR (which now keeps X and Y) and
PRBLNK. BASCALC ends on INC BASH, so VTAB, VTABZ, TABV, CR and LF return
A = BASL with N, Z and C clear. BELL1 counts in Y (X kept, Y = 0); HLINE
returns the last byte written, Y = H2, Z and C set; RDCHAR clears V;
XFER's frame has Z set; $F3F6 clears C. One test held BELL1 keeping Y.
10 still fail. Not from the firmware: BELL1's A and PREAD's A and Y (the
floating bus, which the simulator randomises on purpose, and MAME's
unconnected paddle). Not decidable from one measurement: CLEOLZ's carry,
VERIFY's X = 2, $F411/$F457's X = $FB, and the one blank row more before
the output after HGR and TEXT. $ED34 needs the number text at $0100 (the
formatter's sign position). Left: the 80-column screen holes.

The simulator's paddles are now open by default, as with nothing plugged
in and in MAME's default run: PREAD returns Y = $FF (only its A, the
floating bus, still differs). Follow-up contracts for the cases one
measurement could not decide: monitor.cleolz.carry.001,
monitor.verify.x.001, basic.hires.f411.x.001, basic.hgr.cursor.001 (on
OpenII HGR leaves WNDTOP 0 and the cursor where it was). The lab is asked
to reissue monitor.bell1.entry.001 and monitor.pread.entry.001 with A
masked: it is the floating bus there.

Third round, the 80-column BASIC entries: input saves $04FB and puts it
back after the key (the reference rewrote $FF as $FF), rather than
clearing b3; BASIC output clears b3 first ($FF becomes $F7, which also
explains '$F7 after ctrl-U'; an active $01 stays). Input returns C set and
Y = CH with N and Z from it, V clear; output and $C300 keep A's flags. The
BASICIN and BASICOUT contracts now set $04FB = $FF, the value the lab's
run started with (power-up memory, not set by the text_window setup). A
test that called BASICIN again after an abandoned wait now starts fresh;
a new one checks $04FB after BASIC calls while the firmware is off.

Fourth round, the follow-ups and reissues (ten tickets, all imported).
The carry after CLEOLZ depends only on the entry: CLEOLZ clears it,
CLREOL sets it. VERIFY leaves X = the low byte of the last difference's
address. $F411 and $F457 return X = $F9 + x mod 7; A is the pattern
($F411) or the byte written ($F457), with flags from A. INIT and SETTXT
return Y = BASH and Z set; INIT also clears $48 and selects lo-res.
SETGR is no longer a stub: mixed lo-res, the top 40 rows black, window
rows 20-23, the cursor on row 23. The Monitor prints a carriage return
before every prompt, also at column 0, so each command leaves a blank
row (OLDRST's own carriage return went). Four smoke scenarios and three
tests moved by that row; the stub examples moved from SETGR to READ.

Packing: F8 had 129 bytes free but best-fit, largest first, stranded a
9-byte unit with 52 gaps, 20 of them under 9 bytes. A search showed the
units do fit (about 11,000 steps). `pack()` keeps best fit and, only when
it strands a unit, tries a bounded backtracking search over the same
order; three new tests show the search finding a fit best fit misses,
refusing room that only adds up, and giving up at its step limit.
OLDRST and SETGR are inline in the room before MON and TABV.

5 fail. Four are blank rows above a BASIC result: the reference starts
BASIC by another path than the harness's ctrl-B from the Monitor, so
OpenII's first ']' is two rows lower (the lab's switches.001 note says
these rows were not compared). Typed after a HOME, both ROMs would put
']' on row 1 (hgr.cursor.001). $F411's A in f411.x is HCOLOR's pattern
from $E4, which that setup never sets: random power-up memory here,
$00 on the reference, for a reason not yet measured. $ED34 still needs
the number text at $0100.

Follow-up: the four blank-row contracts are reissued with HOME first
(back to pending; the earlier measurement stays in git at d5007ef), and
basic.hcolor.e4.001 asks who writes $E4 and what MAME's RAM holds at
power-up.

$ED34: FOUT now moves a positive number's text down to $0100 and returns
A = $00, Y = $01, C set; STR$, which enters FOUTC with the sign at $00FF,
is unchanged. X is left as FOUTC leaves it ($00 in the measured run; one
run cannot say whether that is a rule). Every measured contract passes.

The five reissued and new tickets settled the blank rows. With HOME first
the three entry contracts match. Nothing writes $E4 but HCOLOR= (not
reset, cold start, HGR, HGR2 or TEXT), and MAME's RAM starts as $00 at
even addresses and $FF at odd ones, every run (which also explains $04FB
= $FF in round 3). Contract runs now start from that pattern; other tests
keep random RAM, which finds code that reads what it never set.

The real cause of the blank-row differences was a measured difference
nobody had acted on: with no bootable card the reference shows BASIC's
prompt on row 2 under its banner (reset.cold.prompt.001 answer 1, 12-10),
while OpenII still went to the Monitor, a choice from M1, before it had
BASIC. Cold reset now jumps to $E000 (a fixed entry, so F8 still names
nothing in $D000-$F7FF). The contract runner no longer types ctrl-B; the
Monitor tests and four smoke scenarios type CALL -151 first, and two
scenarios dropped an E000G that BASIC had been rejecting quietly.

Ctrl-Reset after that start still goes to the Monitor: the cold start
leaves the reset vector there, and nothing measured says otherwise.
reset.warm.basic.001 asks (owner request). Boot-mode contracts take a new
`warm_reset` setup: power on, the keys typed at the first prompt (keys
queued before power-on lose their first character to the reset's
keyboard-strobe clear), then the RESET line again with memory kept.

The answer: the reset vector is $E003, BASIC's warm start, by the first
prompt, and Ctrl-Reset (also from the Monitor, also twice) gives ']' on
row 23 with the program kept. COLD now writes $E003 before the slot scan
instead of MON (writing it only on the no-card path cost 15 bytes, and F8
then had no layout: the search ran 50 million steps). A card that boots
sets its own vector, as DOS 3.3 does; where the reference writes it is not
measured. The reset also leaves MIXED alone now (answer 6); a test had
held OpenII's own unmeasured MIXCLR.

**The 46 disks on cb4b95c (basic.disks.002 rerun).** The lab's build
matched ours (CD 646834e8 / EF 5e5d3250). Nothing regressed: every disk
gives the captures of the previous build, and every end state is the
reference's. Six capture differences are the cursor's blink phase; the
seventh is timing (Guadalcanal reaches the same screens about 2.5 s later;
Make402 runs about 0.25 s behind). One visible difference: after
PRINT CHR$(4);"PREFIX" under BASIC.SYSTEM, the reference's INPUT shows no
'?', OpenII's does, and BASIC.SYSTEM re-installs its hooks once more.
basic.input.prefix.001 asks what INPUT passes through the hooks, and when.
The local corpus (9 images, candidate only, 15 and 60 s) also matches the
previous run.

Why slower: the 50 measured contracts with cycle counts put OpenII's text
output at 1.5-3.5 times the reference (CLEOLZ 1045 vs 561, $C300 121554
vs 34500, one 80-column character 430 vs 274, HLINE 1158 vs 468), while
its full-screen clears are about 17 times faster. A profile puts CLEOLZ's
cost in writing each blank through STORECELL (about 35 cycles a cell in 40
columns, 63 in 80). A direct 40-column loop (16 cycles a cell) needs 10
more bytes in F8, and no layout fits them; the 80-column version needs
about 36 bytes the internal ROM does not have. Before freeing room,
basic.disks.timing.001 asks which ROM entries Guadalcanal and Make402
spend their cycles in on each ROM (the owner approved the candidate run).

The answers: Guadalcanal is 0.82 s behind (the 2.5 s was the sampling
step), all of it ROM time. MOVE ($FE2C, 40,705 bytes) costs 65 cycles a
byte against 54 (448k), HOME ($FC58) 36k/121k against 16k/34k in 40/80
columns (298k), the 80-column init 122k against 34k, an 80-column COUT
about 480 cycles against 310. Make402 (0.52 s, half in its own code)
loses most in 80-column COUT and two clears through it; OpenII's $F88E is
twice as fast there. MOVE's gap is a subroutine call a byte for the
destination step (3 bytes inline). None of the speed fixes fit F8 yet:
they wait on making room.

INPUT (basic.input.prefix.001): the reference sends '?' through the
output hook itself, then reads with $80 as the prompt character, which
GETLN sends too; after PREFIX, BASIC.SYSTEM swallows both and answers the
read itself. OpenII prompted with '?' as GETLN's prompt character, so no
$80 went out and BASIC.SYSTEM let the '?' through. Now the hooks see
'?', $80, then the read, and $33 is left $80. The stand-in found one more:
in direct mode the reference shows '?' and then ?ILLEGAL DIRECT ERROR, so
'?' now goes out before the direct-mode check. DOS 3.3's READ through
INPUT shows no '?' before and after the change.

**Room for 80-column speed (basic.disks.timing.001 answer 3).** Three
moves made room, none changing behaviour:
- The hi-res core's leaf routines (HPOSN, HCOLADJ, HPUT, HSTEPX/Y, 202
  bytes) went from $C400 to BASIC's span. Only the core calls them, and it
  runs with BASIC's ROM visible.
- The Monitor's messages, register line and banner (moncx.s) went from
  $C800 to $C400 (monmsg.s).
- ctrl-P and ctrl-K (51 bytes of F8) went to the internal ROM (CXPRIN),
  dispatched from CXCMD on bit 4 of the command index so the carry
  ("a number came first") survives.

With the room:
- `$C307` output has its own path (FOUT80, in place of WRAP80's general
  dispatch): 262 cycles a character against the reference's 274 (was
  430).
- CLEOLZ stores 40-column blanks directly. In 80 columns it calls CLEOWC
  ($C400), one run of bytes per bank. HOME takes 18,459/32,142 cycles in
  40/80 columns (was 35,565/121,008; reference 16,450/34,312), and the
  80-column init 32,682 (was 121,676; reference 34,432).
- A new test covers ctrl-K with slot 0, the one hook path without one.

MOVE's inline step (3 F8 bytes) is still to do; F8 has 138 bytes free,
the largest gap 33.

The lab's rerun on 676dd9e (basic.disks.002, basic.disks.timing.001):
- 38 of the 46 disks give the reference's capture exactly, Guadalcanal
  among them; the other eight differ only in the cursor cell's flash
  phase. The INPUT '?' under BASIC.SYSTEM is gone.
- Guadalcanal is 0.433 s behind (was 0.817), almost all of it MOVE (65
  cycles a byte against 54). Make402 finishes 0.033 s ahead (was 0.52 s
  behind).
- In 80 columns the reference writes 6 text bytes per $FDF0 call where
  OpenII writes 1; the screens are the same.

MOVE now steps the destination inline (3 bytes of F8): 53.03 cycles a
byte over 4,900 bytes, against the reference's 54.0 (monitor.move.entry.001:
226 cycles against 227). On Guadalcanal's 40,705-byte move that is about
0.48 s saved, more than its remaining 0.433 s. The lab's rerun on 164c456
(basic.disks.timing.001): Guadalcanal now finishes 0.050 s ahead of the
reference and Make402 0.233 s ahead, with fewer ROM cycles on both.

**Getting ready for READ and WRITE (monitor.cassette.001 sent).** Two
steps that don't wait on the lab's answers:
- Room: the line (HLINEC and HLINC, 178 bytes) moved from $C400 into
  BASIC's last large gap, and BASIC now calls it directly. HDOTC folded
  into BASIC's HDOT. The freed CXTAB slots went to CLEOWC ($02) and
  XESCAPE ($04). $C400 has 187 bytes free, BASIC's area 24.
- The simulator plays a cassette signal into $C060 (a list of gaps, the
  level flipping at each), and `cassette_out_gaps` turns $C020 accesses
  back into gaps, so a test can replay WRITE's output into READ. Its idle
  level and polarity need the MAME cross-check.

**WRITE and READ (monitor.cassette.001).** The lab measured the format on
the reference: a pair of ~250-cycle gaps is a 0, ~500 a 1, most-significant
bit first; the check byte is $FF exclusive-ORed with each data byte; the
tone is X-1 gaps of 402 then 63 x 256 of 652; READ waits for a signal,
sends its own 21 x 256 tone, finds a half-wave under ~460 cycles as the
sync, says ERR on a bad check and keeps the bytes as read, and never
returns from a short recording.
- Written in the internal ROM (cassette.s at $C400, the byte input at
  $C800, the edge wait in the $C3 page's last 17 bytes); the F8 entries pass
  X in Y through HCALLX and ring the bell. WRITE keeps its check in Y, as
  the reference writes no zero page besides $3C and $35; READ keeps its
  check in $2E and the last input reading in $2F, as the reference does.
- In the simulator WRITE gives 16,300 accesses for the contract's 4 bytes
  like the reference, every half-wave within 5 cycles of its nominal
  length apart from each byte's last (about 65 long, inside the reference
  READ's range). WRITE's own recording reads back; a changed bit gives ERR.
- READ classifies a bit by its two half-waves together, so its tolerance is
  not the reference's to the cycle; tests cover lengths inside the
  reference's measured ranges.
- monitor.read.entry.001 asserted a return, which the reference doesn't do
  without a signal, so its observed was empty: reissued with a new outcome,
  `runs_on`. With no stubs left, the unsupported-entry tests and smoke
  scenario use unused ROM ({FILL} in a scenario), which traps the same way.
- The Monitor's W and R commands still report unsupported.

The lab measured the reissued monitor.read.entry.001: with no signal the
reference is still running after 11.4M cycles, with memory as set, no
$C020 access and nothing through the output hook. Two small differences
are left as they are: OpenII's READ writes the input reading to $2F as it
starts, where the reference writes $2F only from the first edge on (it
writes it at every edge once a signal comes); and it waits 9 bytes down the
stack against the reference's 8.

**The Monitor's W and R.** "300.303W" and "300.303R" call WRITE and READ
with the range as M and V take it (A1 from the dot, A2 the number before
the letter); the rest of the line goes on, and a bad check shows ERR.
Two things are OpenII's until monitor.cassette.cmd.001 is measured: X
holds the command's table index, so W's lead tone has 39 gaps; and the
dot opens A1 when a number precedes it, so "0300- 00" appears on its own
line before the tape starts. S and ! still report unsupported.

The lab's answers (monitor.cassette.cmd.001) settled both, and corrected
monitor.cassette.001:
- The carry at entry changes WRITE's tone: with C set the X-1 opening gaps
  are 652 cycles, not 402, and there are 64 x 256 tone gaps, not 63 x 256.
  The first ticket's runs all had C clear. CTONE now does both; READ's
  own tone follows the same rule (the lab saw 22 x 256 from the Monitor,
  but didn't call READ directly with C set).
- The reference's Monitor calls WRITE and READ with C set, X = 1 after an
  address and X = 0 with none; W and R now do the same.
- Nothing is shown before the tape. The dot after a number now opens A1
  quietly (a new mode, M_DOTOPEN) and the line's end shows it when it
  dumps, so "300.303" and the like look as before. ERR lands on the row
  below the line, and the rest of the line goes on after it.
- In the Monitor run two data half-waves were a few cycles shorter than in
  a direct call on the reference, for a reason the lab didn't find; left as
  it is.

**Room for the last features (monitor.cmd.s.001, monitor.miniasm.001,
basic.tape.001 sent).** The ROM had 131 bytes free. First cut: L's
opcode-to-mnemonic table (MNIDX, 256 bytes) is now computed from the
opcode's pattern aaabbbcc: a 32-byte map by bbbcc picks one of nine
8-entry lists (overlapped into 67 bytes), aaa the entry. 139 bytes saved,
all in the $C100 ROM where the mini-assembler can share the tables;
$F88E's own table (INSTAB) is untouched, as programs call it in loops.

Second cut, 122 bytes in the $C800 ROM (the 80-column firmware): the BASIC
and Pascal control tables are one, Pascal searching from the top through
its own entries (its CR, ctrl-V/W reversed) and stopping above the
BASIC-only ones; escape I J K M and the arrows share ESC A-D's entries;
single-bit changes to $04FB and INVFLG use TSB/TRB (C and V untouched, so
what FOUT80 returns is unchanged); RESTATE uses ROMOUT, ROMIN now giving
MSTATE's bank bits. Two gaps the mutations found, now tested: Pascal's
ctrl-V/W direction and BASIC-only controls under Pascal, and $C300 taking
input only for KSW = $C300 exactly.

**$F800-$FFFF on its own (reset.f8only.001, owner requirement).** The
Monitor must keep working when a program replaces $D000-$F7FF in the
language card and keeps only a copy of $F800-$FFFF above it. The owner
gave DOS 3.3's Integer BASIC as the reason. How DOS does this is a lab
question, not something to read out of DOS. A new setup key
(`lc_f8_only`) builds that state; a new check (`same_as_rom`) reruns the
session from ROM and compares outcome, screen and named memory. OpenII
fails at the first character printed: the 40-column display code (about
490 bytes) is at $D000, as are ESCKEY, the banner and HCALLX.

The lab measured the reference: the same screen and memory as from ROM, no
access at all to $D000-$F7FF in the session, and Integer BASIC working from
the owner's DOS 3.3 System Master (INT, CALL -151, 3D0G). OpenII now passes:
- text40.s is split into units and packed with the Monitor in
  $F800-$FFF9; BASIC packs only into $D000-$F7FF. HCALLX and $F88E's body
  moved to the Monitor too, with HCALLX's table in the $C800 ROM.
- That left $F800-$FFF9 329 bytes short, and even the best packing wastes
  about 46 bytes in gaps too small for any unit. The Monitor's less-used
  parts went to the internal ROM: number parser, command lookup, the
  examine/dump/store/arithmetic handlers, escape actions, messages,
  register line and banner ($C800 and the $C3 page's free tail).
- Internal-ROM code reads and writes the user's memory through F8 helpers
  (XLDA1, XSTA3, XLDPC) with the slot ROMs in. This also fixed an L bug from
  the previous round: C600L listed OpenII's internal ROM, not the card.
- A build check (`standalone` in the target) refuses any absolute operand
  or address table word in $F800-$FFFF or $C100-$CFFE that names
  $D000-$F7FF, ABI entries apart (ctrl-B's $E000). Self-tests show it
  failing for code, a table and internal-ROM code.
- Firmware tests run eight Monitor sessions (BRK, ctrl-Y, PR#3, escapes,
  $FB60, $F88E, L and register display, messages and V) with $D000-$F7FF
  filled with $00, $60 and $EA, each compared with the run from ROM.

Left: while the 80-column firmware waits for a key it reads ROM, not the
card's copy (its call wrapper switches to ROM around each call); the
reference keeps the card read. Space afterwards: $F800-$FFF9 160 bytes free,
all in small gaps; $D000-$F7FF 468 (BASIC's, which gained text40's room);
the internal ROM 83 ($C800 48, $C3 tail 23, $C400 9, $C100 3).

**Five more contracts: the plotting position, $F6F0, $44, switches, ROT
(basic.hires.pen.001, basic.hires.f6f0.001, reset.brk.state.001,
basic.hires.switches.001, basic.hires.rot.001).** All 64 contracts now have
reference measurements and pass.
- The plotting position lives only in $26-$27, $E5 and $30. A DRAW or
  XDRAW without AT goes on from where the last shape ended. HPLOT TO starts
  there too, with its deltas taken from $E0-$E2, so the whole line moves.
  OpenII now decodes the position back to x, y (`HPENXY`). The page clear
  and fill no longer borrow $26-$27, because HGR must keep the position.
  The line also lights its start dot itself.
- $F6F0 is the colour lookup with no range check, three instructions, and
  $F6EC checks X and then jumps there. The owner's description matched the
  measurement exactly: 19 cycles, and X of 8 or more reads past the table.
- The BRK handler's $44 encoding already matched every state measured.
  With language-card RAM read it now selects bank 2, as the reference does.
  An ordinary IRQ leaves $44 alone, and OpenII's already did.
- The reference's drawing statements and entries touch no soft switch, but
  its $F88E switches INTCXROM just as OpenII's does. Whether any program
  depends on drawing leaving $C800 alone is still open: the lab named four
  programs worth running.
- Harness fix: status reads' low seven bits are the keyboard latch, not
  bus noise (the reference's PEEK(49173) read 13 after Return). The noise
  self-test now uses empty slot space.
- ROT is used in full, modulo 64, on a staircase path. It is measured but
  not yet implemented. The contract passes because its setup prints only
  the collision count ($EA, 0 at ROT=8), which the quarter-turn code also
  gets; the dot lists in its answers are the real target.

**Lowercase, $FB60, $F88E and L (four owner-requested contracts).**
- BASIC reads a-z as capitals outside strings, REM and DATA; GETLN leaves
  the keys as typed.
- $FB60 clears the window and puts OpenII's own banner, centred, on
  row 0.
- $F88E decodes as the 6502 did. The owner said BRK and the 65C02's
  additions count as one byte, and the lab confirmed it: 151 opcodes are
  defined, and all 27 additions (not 22) decode as undefined.
- L lists 20 rows in the reference's layout.

Room was the hard part: the main ROM's free bytes are all in small gaps.
The decoder went into the internal $C400 ROM, and L's tables and helpers
into the unused $C100-$C2FF ROM, both reached through HCALLX. L prints
through XCOUT, which puts the slot ROMs back around COUT, so a printer
card still gets the listing.

Two ticket problems went back to the lab. Its capture again trimmed a
blank row. Exact cycle counts had moved into observed, where the checker
compares them exactly. The first L contract also had a flaw of mine:
only half of its 20 instructions were defined, so the reference listed
the lab's own memory, and its $3A value could not be reproduced.

**Every contract measured; seven answers changed OpenII.** The lab
answered the 21 contracts still waiting. Fourteen passed as they stood. The
other seven, and what changed:
- BRK saves its address + 2, as the Monitor shows it, and S one below the
  interrupt's pushes.
- IOSAVE saves its own S and returns A = P, X = S.
- CLREOP and HOME return A = the row base's low byte and Y = 0.
- The slot scan reads $Cn05, $Cn03, $Cn01 in that order, and enters with
  $00-$01 = $Cn00, $07F8 = $Cn, X = 0 and Y = $FF (from a replacement
  ticket that carried the registers).
- Ctrl-Q in 80 columns keeps each row's first 40 characters and the
  cursor's row.
- $C305 runs no escape mode: RDCHAR does, in both widths. The 80-column '+'
  cursor stays, through a new $C3 entry RDCHAR calls.
- A hi-res line steps across or down, never both, and shapes wrap at the
  edges. One measured line fixes the rule: across while
  (i+1)|dy| <= (j+1)|dx|, the one rule in the matching family that ends
  every line on its target. XDRAW counts the dots it lights, ROT is at $F9,
  and HPLOT TO with no earlier dot draws anyway.

The first basic.hires.001 ticket lacked the blank row before the prompt;
the lab's capture tool had dropped blank rows, and a replacement restored
it. Three of the seven contracts had guessed the old behaviour in their own
asserts; those were corrected to the measured values. Two checker fixes:
P's bits 4 and 5 are not compared (MAME shows bit 4 set), and cycle counts
compare as numbers.

Not done, and left for a decision:
- DRAW leaves its plotting position at the shape's end (answer 5), and
  rotation turns by eighths at larger SCALE (answer 3).
- BRK's $44 state byte has the reference's bits 0 and 6 only (answer 3).
- The hi-res core still switches INTCXROM, where the reference touches no
  switch (answer 10).

**The 46-disk set matches (basic.disks.002).** On 2d7835f Street Scenes and
Make402 end as on the reference, and every other disk in the set gives the
reference's final text screen and 40/80-column state. The one remaining
difference is a cursor cell caught mid-blink at the moment of capture.
The lab's build was checked against ours: HEAD rebuilds to the same CD and
EF CRCs it reports. The path there, over a day: TRACE under BASIC.SYSTEM
was a stack layout, and every other failure was a ROM routine a program
calls by address. None of those routines was in a manual's entry table;
all were found by running the disks.

**Four disks fixed; Make402 does arithmetic (basic.hires.002).** The rerun
on adf315e: CtC Boot, Intercept, the ProDOS 1.7 menu disk and the 1.1.1
disk now match the reference, hi-res pages included, and nothing that
matched before broke. The reference's $1C rule and fill phase are exactly
OpenII's (HCOLOR's byte in even columns, bits 0-6 inverted in odd ones for
coloured bytes). Street Scenes got one call further, to $DAFB (a new line;
it returns $F2, the return code inverted, which CRDO now does too). Make402
computes a percentage with BASIC's own number routines, called by address:
integer to FAC, FAC to ARG, divide, times ten, integer part, back to FAC,
to text, print. Every one already existed in the port; they are jump
entries now. $F88E, the only Monitor routine among them, gives an
instruction's length: OpenII has no disassembler, so it is a new 64-byte
table built from harness/opcodes.py, two bits an opcode, checked against
that table for all 256. Make402 reads only the length.

**What the remaining disks call (basic.disks.001).** None of the last
differences was BASIC.SYSTEM. Each was a ROM entry that a program calls
directly and OpenII lacked or placed elsewhere. Street Scenes calls $FB6F,
not $FB38 (OpenII's code at $FB6F simply ran on). The ProDOS 1.7 menu disk
calls $FE95 to send output to slot 3. CtC Boot, Intercept and a ProDOS
1.1.1 disk call BASIC's hi-res routines by address: $F6EC (HCOLOR= X),
$F411 (position), $F457 (plot) and $F3F6 (fill the page). The two "new"
failures were not regressions: the same calls had landed in other code
before. The hi-res position is a calling convention as much as an entry,
since programs plot through the bytes $F411 leaves: the row address at
$26-$27, the byte column at $E5, the dot's bit plus bit 7 at $30, the
colour pattern at $1C. OpenII's hi-res core now keeps its position there
too, sharing $26-$27 and $30 with lo-res, as the reference does. SETVID
($FE93) sits two bytes before $FE95, so it is now a branch into code kept
in OUTPORT's file.

Left for later: Make402 calls $F88E (an instruction-length decoder; OpenII
has no disassembler) and then eight Applesoft internals. ONERR without the
manual's repair routine leaks 9 bytes of stack per handled error on the
reference, until OUT OF MEMORY and then a crash; OpenII does not leak.

**The hook works; the line number needed $ED24 (basic.trace.003).** On the
67e7c61 build BASIC.SYSTEM takes OpenII's trace "#" as its statement hook
exactly as on the reference (same stack, same $F8, jumps to $D820), and
20 of the 24 differing disks now match, Yellow Submarine among them. When
BASIC.SYSTEM does show a trace, it prints the line number by calling
$ED24, which OpenII lacked: now BAS_ED24, LINPRT plus SEC, whose string
loop already leaves the reference's registers. Still open, in
basic.disks.001: Street Scenes calls $FB38 (one byte below SETTXT, so not
even a stub fits there until its interface is known), three disks that
end empty or in the Monitor, and two disks that matched before this build
and now fail (CtC Boot's TYPE MISMATCH, Intercept's BRK). The likely
reason they newly fail: BASIC.SYSTEM now runs every statement through
$D820, a path little used before.

**BASIC.SYSTEM's statement hook is a return address.** With the candidate
measured (owner-approved), the trace mystery resolved into layout.
BASIC.SYSTEM keeps $F2 at $A5 so that BASIC prints a "#" before every
statement, and uses that "#" as its hook into the statement loop. It
recognises it not by any flag but by the stack: at COUT, the return
addresses $DB66 (inside $DB5C's output routine) and $D812 (BASIC's trace
code) must be on top. It then resets S from $F8 and runs the statement at
$D820 itself. On OpenII the return addresses were wherever the port had
put the code, so BASIC.SYSTEM treated the "#" as ordinary output and
printed it. Now the trace's JSR sits at $D810 (inline entry BAS_D80E,
reached by a jump from GONE so the stack is the loop's own) and OUTDO's
JSR to COUT at $DB64 (BAS_DB5C inline). A test checks the four stack bytes
and that $F8 matches. Two fixed addresses that are nobody's entry point
but which software reads off the stack: the lab flagged them for review,
and the owner approved.

**COUT1's own rules; a byte that line input shifts.** COUT1 measured
directly: only $80-$9F are controls, $00-$7F go to the screen as they are
(a $0D without bit 7 is a screen code, not a return), only $A0-$FF are
masked by INVFLG, and Y is saved in $35 on every call. OpenII had treated
any code with low bits below $20 as a control. Separately, the reference's
line input shifts $07F8 right one bit for every key (the ']' prompt and
INPUT; GET does not). Odd, but measured, and $07F8 is the byte cards read
to learn who owns $C800, so OpenII does the same. BASIC stores S in $F8
before every statement, which BASIC.SYSTEM reads when a trace's '#'
arrives; OpenII now does too.

The trace answer went further than the question: the values BASIC.SYSTEM
reads are identical whether or not TRACE was typed, so the decision lives
inside BASIC.SYSTEM. Without a TRACE it takes its hooks out after the
first untraced line. Whether $F8 was what OpenII got wrong needs a run of
the candidate. The 41-column scroll matched after all (the lab had misread
a row); the reference's scroll takes 18,120 cycles for the full window,
OpenII's 20,858.

**Who decides a trace; what the holes hold (four tickets).** BASIC itself
was never the TRACE problem: without a disk the reference traces whenever
bit 7 of $F2 is set, before every statement, exactly as OpenII does. Under
BASIC.SYSTEM the '#' reaches BASIC.SYSTEM's output routine on both
machines, and that routine decides whether it shows, from TXTPTR, $F8, $F2
and the hooks. So OpenII differs in some byte BASIC.SYSTEM reads, not in
its trace code; basic.trace.002 asks the lab to compare those bytes on the
two machines rather than us guessing which.

The holes software reads now hold what the reference leaves there: $067B
the A of the last BASIC call, $077B $0D after a return, $04FB $09 while
waiting for a key, $81 after PINIT and $FF after ESC ctrl-Q; $06FB is never
written. That took OpenII's own uses out of them: the call results now go
back on the stack, and the Pascal cursor flips the cell between normal and
inverse forms instead of saving it, so it needs no storage.

KEYIN now draws its own cursor, $FF alternating with the character about
four times a second, as measured; it explains the plain space the lab saw
at the reference's prompt. COUT1 returns a printable character masked by
INVFLG, which is how $DB5C came back $01 for an inverse A.

**ProDOS boots (basic.dos.004, text80.holes.001 replaced).** The lab ran
the candidate against the reference on one disk per distinct PRODOS file in
the archive (44, from 1.0 to 1.9): the same MACHID everywhere. The rule
behind the signature held up on the reference: OpenII's bytes patched in
start ProDOS 1.1.1 and BASIC.SYSTEM 1.5, the same bytes with one bit flipped
do not, and the 166 archive images that read $FB09-$FB10 (ProDOS loaders,
copy programs, Merlin, Print Shop Companion, Ultima IV) behave the same with
them. SIG_FB09 is no longer marked verify.

What the boots exposed instead: TRACE. Under BASIC.SYSTEM about 20 disks
differed only by trace output, and on Yellow Submarine the trace text broke
a BRUN. BASIC.SYSTEM leaves $F2 = $A5 after every command; OpenII traces
whenever bit 7 is set, the reference does not trace there, yet without a
disk it does trace for a POKEd $A5. That contradiction is asked in
basic.trace.001 rather than guessed at. TRACE and NOTRACE themselves now
store what the reference stores (a shift right, TRACE adding bit 7).
Street Scenes and the Mathe disks call $DB5C, which prints a character:
a new entry, a jump to OUTDO. Quitting the 80-column firmware leaves $F7 in
$04FB, as ctrl-U does on the reference.

The replacement holes ticket corrects the earlier "no dependency": the
lab's first boot scan had failed on every image. Software does read what
the firmware leaves in the slot-3 holes: $04FB on 98 images, $057B and
$047B, and $077B, $07FB and $067B by a handful (Crime and Punishment,
Graphics Magician IIe, FrEdSender, MouseDesk). What the reference leaves in
the last three is asked in text80.holes.002; OpenII keeps Pascal state
there today.

**The Open A2 ROM Specification (OA2FS).** The owner approved it as a
source (MIT, prose and tables; the owner checked it holds no ROM code). Run
against the 54 open contract questions it answered 15, partly answered 14
and was silent on 25. Two answers moved OpenII to documented locations:
the lo-res row pointer is GBASL/GBASH at $26-$27 (PLOT's input there; we had
thought it undocumented and used the scroll pointer at $2A-$2B), and the
Monitor's parse mode is MODE at $31 (we had reused the cassette checksum
byte at $2E). Where it disagrees with the 1980s manuals or looks doubtful
(SETINV/SETNORM leave Y alone, PRBL2 keeps X, the language card after
reset, COLOR's nibbles), the manuals stay and the lab decides. It does not
cover $FB09-$FB10.

**An original ProDOS signature.** The owner's decision for $FB09-$FB10:
not the reference's bytes but OpenII's own, 'OpenIIz_' in high-bit ASCII,
chosen so that the acceptance rule for ProDOS 1.1.1's read holds (each byte
with bit 5 masked, added, rotated left through nine bits; $75 at the end).
The rule is a C model posted on the Applefritter thread about the Open A2
spec (AF-A2FS; read for the algorithm only, the thread's images show raw
ROM bytes and were not opened). The same thread recalls a string compare
instead, which is why the entry stays marked verify. A sum would explain the lab's finding that one changed byte
is enough to fail. The bytes are a data entry with the owner's approval, as
the identification bytes are, still marked verify: basic.dos.004 asks the
lab to boot ProDOS on the candidate and to test the rule on the reference by
patching in OpenII's bytes, and the same bytes with one bit flipped, so no
reference byte has to cross. The test checks the rule and that it fails on a
changed byte (bit 5, masked, does not count).

**ProDOS and the edge cases (basic.dos.003 again, text80.cursor.002).**
The lab ran the candidate image (the owner allowed it) with ProDOS 1.1.1
and BASIC.SYSTEM: OpenII's banner, ProDOS's, then UNABLE TO EXECUTE BASIC
SYSTEM, with MACHID $02 where the reference gives $B2. Comparing the two,
the ProDOS loader reads $FB09-$FB10 (all but $FB0E) together, and changing
$FB09 or $FB10 alone on the reference reproduces OpenII's failure exactly.
Our $FBB3, $FBC0 and $E000 were already right. The bytes needed are not in
TN-MISC-07 (checked: its table covers $FBB3, $FB1E, $FBC0, $FBDD, $FBBE and
$FBBF only), and the ticket rightly does not give them: how OpenII gets them
is the owner's decision.

The 80-column edge cases mostly confirmed the rework. Two fixes: CLREOL
and CLREOP called directly clear from $057B, not CH (CLREOL has two bytes
before CLEOLZ, so it now branches to a six-byte continuation placed in
CLEOLZ's inline entry, after its JMP); and a POKE 1403 past the window's
width puts the next character at column 0 of the same row, where OpenII
wrote outside the row. RDKEY on the 80-column display draws nothing and
hands the hook the main-memory byte at (BASL),CH, whatever column that is.
A comma or TAB( straight after HTAB already matched: both start from
$057B, and the first space lands at the HTAB column.

**The 80-column cursor (text80.cursor.001).** The answers gave the whole
model, so the rework took one pass. The firmware's column lives in $057B,
its row in CV with a copy in $05FB, and on the 80-column display CH is left
0 after every call; $047B remembers the CH the firmware left, and a CH that
differs from it (HTAB, POKE 36) moves the next character there. That last
rule explains two oddities at once: POKE 1403 works because CH still equals
$047B, and HTAB 1 does nothing in 80 columns because it stores the 0 that
is already there.

OpenII's code kept using CH as the column internally: WRAP80, the single
way into the firmware, now syncs on the way in (CH, or $057B if CH is
unchanged) and on the way out ($057B, CH 0, $047B, $05FB). Outside the
firmware, the readers that need the real column (the comma, TAB(, LIST's
break, GETLN's right arrow, the Monitor's line-start checks) go through a
new CURCOL, which reads $057B with the 80-column display on, as the
reference's TAB( and comma do. POS(0) still reads CH and so gives 0, as on
the reference. HOME clears $057B too, since CH alone no longer moves the
cursor. The old occupants of $057B and $05FB moved: GETKEY80's saved cell
to the stack, the Pascal cursor's to $077B (WRAP80's function code went to
the stack to free it) and the GOTOXY column to $07FB, written only by
Pascal's GOTOXY.

Tests that read CH for the 80-column cursor now read $057B and require
CH 0; the comma test had used HTAB and POS(0), neither of which works that
way on the reference, so it prints n characters and reads $057B instead.
What is left (Monitor routines called directly, RDKEY with the firmware on,
a comma straight after HTAB) is asked in text80.cursor.002.

**Fourth ticket round (basic.dos.003, basic.zp.002 again,
monitor.fd10.dispatch.001, monitor.rdkey.dispatch.001, text80.holes.001).**
Only one contract failed on import ($04FB reads $01 when the firmware is
active: bit 0 now means MouseText off), but three answers changed things:

- RDKEY, not KEYIN, shows the cursor: the hook is entered with the cell
  already flashing, A = its original character and Y = CH, and putting it
  back is the hook's job. KEYIN now restores A; IN80 restores it in 40
  columns; $FD10 is the bare JMP (KSW). The first version keyed the cursor
  on $04FB, which a test machine without a reset (and the archive's
  POKE 1275,87) broke; RD80VID is the switch now.
- $F3 is FLASH's mask on the reference ($40; NORMAL, INVERSE, $F273 and
  cold start 0) and nothing else, so HPLOT's flag moved to $EB.
- The 80-column cursor column lives in $057B on the reference, CH is reset
  to 0 per character, and 41 archive programs POKE 1403 to centre text.
  OpenII keeps it in CH. That is a rework of the shared text path (GETLN,
  POS, HTAB, LIST's break), so text80.cursor.001 asks how the reference's
  BASIC and GETLN find the column before any code moves.

The zero-page scan found real users of BASIC's internals: CALLed code reads
its own address from $50-$51, SSI loaders read the first string descriptor
at $55, and programs POKE parameters into $0E-$17 and $8B-$8E for their
machine code. OpenII matched every one, and never writes $17; these are
tests now. The $D820 TRACE/ONERR sequence matched the reference row for row
without changes. ProDOS with the candidate is not measured: the lab may not
read dist/, and this side has no ProDOS image in the corpus manifest.

**Third ticket round (basic.dos.002, basic.list.wrap.001, basic.start.002,
basic.zp.002).** These came straight back from the questions the second
round raised; the owner confirmed the review before import, since the lab
had placed them in `ready/` itself. Two contracts failed on import, both
small: $D665 leaves X and S at $F8 (Microsoft's stack reset used $FA; the
lab found nothing that depends on it, but matching costs nothing, and every
RUN now resets to $F8), and a typed CALL 57344 shows two blank rows, so the
cold start's own CR is back. The disagreements of the last round went the
other way each time: the SCRN( example was the mistake, not the wrap rule,
and "one blank row" was the power-on case (OpenII's power-on checks still
pass with the CR restored).

LIST in 80 columns breaks at column 73, and the window width does not move
the break; OpenII keeps the 80-column cursor in CH, so LSTWRP only picks the
threshold by RD80VID. (The reference's CH reads 0 mid-line in 80 columns:
asked in text80.holes.001.)

The real news was answer 3: ProDOS's BASIC.SYSTEM checks for $4C at $E000
and MACHID bit 5, then calls $D665, $D7D2, three more BASIC addresses and
one more Monitor address. They are now entries, all thin jumps: $D43F
(the prompt without its CR, the second instruction of MAIN), $D820 (one
statement, then NEWSTT; Z set is a syntax error, and ONERR's stack mark is
taken as GONE takes it), $F273 (normal text: INVFLG $FF, $F3 zero) and
$FD10 (RDKEY without its cursor role: JMP (KSW)). $F3 is OpenII's HPLOT
flag, so $F273 clears it; what else the reference keeps there is asked.
Contract asserts now cover X, Y and S as well as A, with a self-test that
each fails on a wrong value. The SNES disks are not in the lab; the owner
would need to supply them.

**MAME runs stay headless.** `-video none` was not enough on macOS: SDL
still registered MAME as a foreground app (Dock icon, keyboard focus taken
from the terminal), which `lsappinfo` showed. The harness now sets SDL's
dummy video and audio drivers and SDL_MAC_BACKGROUND_APP for every MAME
launch; the same smoke run showed no app registration and all 8 scenarios
still pass on the MAME tier.

**First lab ticket (basic.crunch.001).** The loop works end to end: the lab
session measured, the owner reviewed, `--import` vetted it and made the
contract `measured`, the runner failed OpenII exactly where it differed,
and the fixes made it pass. The reference starts each LISTed line with a
space and gives a keyword a space of its own after the number (` 10  IF`),
sends a CR before LIST's first line, and prints a CR before the `]` prompt
even at column 0. One bug of ours on the way: LIST's CR came before the
range check, so `LIST 20,30` ended with two blank rows. The ticket's twelve
AT/ATN/TO examples are now tests (all passed unchanged).

**Lab request.** `docs/lab-request.md` gathers every pending contract's
setup and questions (36) for the research role: the held-out validation
step of M5 starts there.

**Saved programs.** Spec 6.E asks for tokenized programs as well as typed
source: a test builds a program image from AS App. F token values and
Microsoft's line layout, as a loader would, and checks LIST and RUN.

## 2026-12-09 — M4 BASIC and low-resolution graphics

**State.** BASIC is Microsoft BASIC for 6502 1.1 (MIT), translated by
`tools/msport.py` (MACRO-10 to Merlin32, REALIO=4, LNGERR=1) and then
maintained by hand; every change is marked `OpenII:` and visible with
`msport.py --diff`. The Applesoft surface (token table and values, zero-page
layout, statements, ONERR/RESUME, TRACE, SPEED, HIMEM:/LOMEM:, DEL, POP,
graphics statements, USR/& linkage) is original code in `src/basic/apple.s`,
written from the Applesoft manual. Monitor lo-res routines (PLOT, HLINE,
VLINE, CLRSCR, CLRTOP, NEXTCOL, SETCOL, SCRN) and PREAD are in
`src/monitor/lores.s`. Image 12,780 bytes used: basic 5,828, math 2,449,
apple 907, text80 817, monitor 672, $C800 550, io 491, text40 413, reset 228,
lores 155. 63/68 entries; 273 tests; 34 contracts, all PASS, 0
reference-measured; 7 smoke scenarios.

**Placement.** BASIC is about 9.2 KiB of code that need not sit at fixed
addresses beyond its entries, so the build learned packing: `*@unit` splits
a module into relocatable units, packs fill spans in order (E000-F7FF, then
D000-DFFF), and data-only units fill leftover holes. Two lessons: a 923-byte
table unit wasted gaps until the tables were split; a branch crossing a unit
boundary is a build error, so units were merged where branches demanded it.

**Defects found, by category.**
- Translation (3): the translator folded addresses into numbers, which was
  harmless until the zero page moved. LDXYI/LDWDI pairs (FAC temporaries,
  RNDX, DSCTMP, TEMPST) pointed at the old layout, so SQR overflowed and
  PRINT crashed into JMPER at $0090. Fixed in the translator (symbolic
  `#<`/`#>`), then 32 folded immediates in the maintained sources. Lesson:
  any number that came from a symbol must stay a symbol through translation.
- Upstream (2): INLIN's `BCS GDBUFS` (should be BCC); ISCCAP compared a key
  already masked to $03 with $83.
- Ours (4): ONERR re-entered through GONE, so TRACE showed the erring line
  twice; the & vector was never set; a global label with a `:local` operand
  (the lint caught it); GETLNZ's extra CR put a blank line before each
  prompt.
- Test mistakes (5): a RESUME test whose error could never be fixed (an
  intended infinite loop); the manual's space-dropping (`HEN20`, `ATN (1)`)
  mis-expected; a DEL test that deleted its own GOSUB target; stub-based
  tests that still used PLOT and BASIC_COLD as the unimplemented example.

**Corpus.** 9 titles run under MAME (candidate only). 4 DOS 3.3 titles stop
at $D4F4: a jump into what is, in OpenII, a math constant table, so some
software calls a fixed address inside BASIC. ProDOS 8's BASIC.SYSTEM refuses
the ROM ("UNABLE TO EXECUTE BASIC SYSTEM"). Neither fact is in a public
document used here; both are contract questions (`basic.start.001`), not
guesses.

**Isolation.** BASIC questions went through a research agent reading only
the Applesoft manual's OCR text; the agent reported "not stated" where the
manual is silent (true = -1, TRACE format, FLASH value), and those became
contract questions rather than guesses. One unsourced phrase found its way
into a contract question and was removed before the gate.

## 2026-12-09 — M3 80 columns, auxiliary memory, language card, interrupts

**State.** The built-in slot-3 firmware: fixed $C300-$C316 bytes (entry,
BASICIN $38, BASICOUT $18, Pascal 1.1 signature $01/$88 and entry offsets,
AUXMOVE, XFER), 57 bytes of $C3 page code, 550 bytes at $C800 (call wrapper,
interrupt/BRK handler, AUXMOVE, XFER) and about 820 bytes of 80-column logic
in the $D000 region. The 40-column engine became width-aware through
STORECELL/LOADCELL (even columns auxiliary, odd main), so the Monitor, GETLN
and every screen entry work in 80 columns unchanged. Reset now does what
TRM87 p.93 lists (AN2/AN3 on, LC ROM-read/RAM-write bank 2, $04FB=$FF,
$C800 released, beep, cursor at the bottom). Image 3,424 bytes used; 50/66
entries; 208 tests; 23 contracts, all PASS, 0 reference-measured; 6 smoke
scenarios agree across both tiers.

**Design forced by the manual.** Programs copy $FFFE into language-card RAM
(p.151), so the IRQ vector must land below $D000. The handler sits in the $C3
page and at $C800; every firmware call and interrupt goes in through $C3xx,
which also switches the motherboard's $C800 ROM in. The 80-column logic stays
in $D000 because the wrapper switches the ROM in around each call (and back,
same bank).

**Test yield.** 30 firmware tests (`tests/firmware/test_text80.py`),
including a hardware IRQ taken in eight memory configurations (the user's
handler must see the standard state, the program everything as it was), the
aux-stack protocol at aux $0100/$0101, and BRK saving $44-$48 from the
auxiliary stack. The new build lint (global label + `:local` operand) caught
one more instance in new code (`XFER_I`) on the first build.

**Emulator facts (both new, see testing.md).** MAME's natural keyboard drops
control characters and types slowly; the first 80-column scenario failed in
MAME for that reason, not for a firmware fault, so the lint now refuses
control characters in typed text. Auxiliary RAM is readable from Lua only
through the ext80 device's save item; the probe reads the text page from
there, and the 80-column scenario agrees with the sim byte for byte.

**False positives.** Four in the first run of the new tests, all in the
tests: an 81st character wrapping as expected, uninitialised main RAM
assumed zero, a consumed escape-ending key, a missing helper attribute.

**Gaps.** MSLOT is recorded but another card's $C800 space is not restored
after an interrupt. Language-card write-protect is not restored after a
firmware call (it cannot be read). Both are contract questions.

## 2026-12-09 — M2 disk boot (Disk II: DOS 3.3 and ProDOS 8 to the BASIC hand-off)

**State.** Booting needed no new boot code. M2 adds the documented $FE1F
identification return (TN-MISC-07) and the means to test booting: disposable
disk media in the MAME runner, a generated original test disk, a simulator
stand-in for the boot card, a RAM-only `peek` probe step, and the corpus
manifest and runner. Tests: 171. Contracts: 18. Smoke: 5 scenarios, both tiers
agree.

**Corpus (`images/` plus `~/Downloads`).** 33 unique images (1 duplicate
file), 32 titles. 9 are 140K images runnable on Disk II. With the candidate
(15–30 s each, about 2–3 s wall time):
- ProDOS Users Disk: ProDOS 1.0.1 loads, relocates and shows its banner, then
  "UNABLE TO EXECUTE BASIC SYSTEM". BASIC.SYSTEM needs Applesoft in ROM
  (PD8TRM App. A), which is M4.
- 5 DOS 3.3 disks: DOS initialises, then enters Applesoft cold start at $E000
  (BASIC_COLD stub, M4).
- 2 titles run their own loaders: one reports it needs a Mockingboard (true:
  slot 4 is empty), one is on a graphics page.
- 1 ProDOS data disk correctly says "UNABLE TO LOAD PRODOS" (it has no PRODOS
  file).
- No title reached any unsupported entry other than BASIC_COLD.
- Reference side NOT_RUN for every image: denominator 0.

**Identification bytes: measured effect (local experiment, not shipped).**
With the $FF placeholders, ProDOS 1.0.1 installs a different system global
page: device vectors point to $90xx, and the $BF40 text is shifted a byte.
With the documented $FBB3=$06/$FBC0=$E0 the vectors point to $D0xx (language
card). The banner reads "APPLE ][" and MACHID ($BF98) reads $00 either way.
Without a reference run neither is known to be right: questions are in
contract `id.fe1f.carry.001`.

**Decision (2026-12-09).** The project owner approved the documented values,
and $FBB3=$06 and $FBC0=$E0 now ship. The build refuses data bytes that have
no recorded approval.

**Source discipline.** TN-MISC-07 and TN-MISC-02 were read at prodos8.com.
The ProDOS 8 TRM was used for prose and tables only. Its listings, including
the global-page listing that has MACHID's bit layout, were treated as
off-limits, so MACHID is compared between runs, not decoded.

**Isolation.** The Disk II card ROM runs only inside MAME. The simulator's
stand-in card is original code. The new `peek` step refuses $C000 and above,
both in the plan builder and in the Lua probe, so it can never carry ROM bytes
out. Images are mounted as private copies, and each original's SHA-256 is
checked after the run. `~/ADB.DISASM.dsk` turned up in a home-directory search;
by its name it may hold a disassembly, so it was not opened or scanned.

## 2026-12-09 — M1 monitor

**State.** 1,891 bytes used (monitor.s 672, io.s 487, text40.s 290,
reset.s 270, fixed-entry glue 126, inline entries 46). ABI: 59 entries; 43
implemented, 14 stubs, 2 data pending. 27 new entries come from the public
manuals and the fileformats.org index (see `docs/sources.md`); 13 entries in
all are `verify: true`. Contracts: 17; 16 pass
on properties, 1 UNSUPPORTED, **0/17 reference-measured**. Tests: 153 in about
5 s. Smoke: 4 scenarios, both tiers agree.

**What M1 added.** The Monitor's command line covers examine, range dump,
RETURN continuation, `.addr`, deposit with `:` continuation, move, verify, `G`,
`I`/`N`, one-byte `+`/`-`, Ctrl-E register display and change, Ctrl-P and Ctrl-K
slot redirection, Ctrl-Y, Ctrl-B and Ctrl-C, several commands per line, and a
bell that drops the rest of the line for an unknown command. GETLN does left-arrow
rub-out (cancel at column 0), right-arrow pickup, Ctrl-X cancel, a bell past
240 characters and cancel at 256, and stores control characters without echoing
them. RDCHAR handles ESC @ A–F and the I/J/K/M motion mode. BRK saves to the
documented $3A/$3B and $45–$49, and a cold start points $3F0 at the documented
$FA59. Tightly spaced entries are one-to-five-byte inline sequences that run
into the next entry; the build asserts each ends exactly there
(`falls_into`).

**Failures found by the tests, by category.**
- Toolchain (1): Merlin32 local-label scope on a labelled line. Found by a
  firmware test (`:EA` stored $99 at the wrong address). Undetectable in the
  listing, which shows `ozunid_` names, so the build now lints source.
- Harness (2): `set_pc` was mid-instruction in MAME. It passed in M0 by luck
  of timing and was retired. A contract with a misspelt outcome crashed the
  runner; it is now a validation ERROR.
- Firmware (1): dumps that start at column 0 (`.addr`, RETURN) omitted their
  address.
- Test bugs (3): a wrong expected address (`12300a` really is $300A), a
  helper that matched the live prompt line, and a stack-balance test that gave
  VERIFY random 64K ranges.

**Tier disagreement (true positive).** `monitor_brk` first showed Y=5F
(sim) against Y=FF (MAME). G loads Y from the register save area, which a
cold start does not set, so each tier showed its own power-on RAM. The
scenario now sets Y. Whether a cold start should clear $45–$49 is a reference
question (contract `reset.brk.save.001`).

**Isolation.** No reference ROM, listing or disassembly was read. MAME runs
kept the candidate-identity check. Sources are listed in `docs/sources.md`.
applelogic.org failed TLS and was not retried around the error.

**Deferred.** L (disassembler), `!` (mini-assembler), S (search), cassette W/R,
ASCII input mode, the $44 memory-state byte and IRQ aux/LC save (M3), and
80-column firmware.

## 2026-12-09 — M0 skeleton

**State.** The image is 16,384 bytes and reproducible (two builds are
byte-identical; a test enforces it). 856 bytes are used. ABI: 32 entries
seeded; 18 implemented, 12 stubs, 2 data entries pending review. Contracts:
9; 8 pass on properties, 1 UNSUPPORTED (80-column firmware), **0/9
reference-measured**. Smoke: 3 scenarios, passing on the simulator and MAME,
with the tiers agreeing.

**Isolation.** No reference ROM, listing or trace was read, and the
reference firmware was not run. The MAME runs used the local `apple2e` set for
the character and keyboard ROMs only. Every run was checked by in-emulator
hashes to have loaded the candidate.

**Emulator discrepancy / finding: the fill byte is not neutral.** The image
was first filled with $00 (BRK), so a stray jump traps and reports itself.
MAME 0.284's `apple2ee` then segfaulted before the first frame. Bisection
over the fill range found a single byte: **$FBC0 = $00**. That address is a
publicly documented machine-identification location, and $00 is the value
that identifies a IIc, so the driver probably takes a IIc-only path on it.
Lessons:
1. Identification bytes must never be left to the fill, so pending `data`
   entries now require an explicit `placeholder` ($FF for now, an
   unclaimed value). The build refuses a pending data entry without one.
2. Real software reads these bytes too. The approved values (spec 6.F) are a
   research and review item, and until then programs that identify the
   machine will not recognise it.
3. Possibly worth reporting upstream: a ROM byte should not be able to
   segfault the emulator.

**Harness bugs found by its own guards.**
- The smoke runner's candidate-identity check fired first and correctly, but
  for the wrong reason: the probe had crashed and written nothing. The runner
  now reports "probe wrote no status" with MAME's exit code before it checks
  identity.
- The simulator did not model the RESET line clearing the MMU's memory
  switches, so a reset with language-card RAM mapped fetched its vector from
  RAM. A firmware test caught it, and `IIe.reset()` now models it (it needs a
  MAME cross-check).

**Open research questions** are listed in each contract's `questions` and in
each `verify: true` entry of `abi/entries.json`.
