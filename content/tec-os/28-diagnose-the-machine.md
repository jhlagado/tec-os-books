---
title: Diagnose the machine
parent: Tecos
nav_order: 28
nav_group: "Inside Tecos"
---

# 28. Diagnose the machine

<!-- Checked against Tecos faabc28 and its starter card on 5 December 2026; captures are rerun with scripts/recapture.py. -->

A machine stopped before its command prompt needs a recovery path that
works without files or loaded drivers. Tecos supplies an error code and
`R retry>` for card initialisation and mount failures. Checking the board
itself requires a separate diagnostics program under its monitor. That
program prints a serial result for each check. Model results and physical
board observations remain separate kinds of evidence.

## The diagnostic prompt

Card failure enters `DIAG`. It prints `No volume mounted, error ` and
a two-digit hexadecimal code while the character LCD shows `CARD?` on
its last row. Initialisation reports `01h`–`04h` or `0Bh`.
Container validation reports `20h`–`2Ah`.

The retry prompt accepts a key at a time. It echoes original case and
ends the line. `R` or `r` restarts card operations. Other keys produce
another prompt. Masking for comparison therefore does not alter a digit's
echo.

The reply must use a console already available before mounting. Cold
boot selects PICO9918 when its display responds and the Matrix switch
enables the keyboard. Otherwise it uses serial. GLCD cannot supply this
prompt because its driver has not yet loaded from the card.
Without active PICO or an attached terminal, only LCD `CARD?` is visible.

The following empty-socket model capture uses PICO9918 and its matrix
keyboard. H repeats the prompt and no serial output is produced:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --card none --board pico --screen H. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
No volume mounted, error 01
R retry> H
R retry>
```

Retry reruns the card path without resetting the board. `R` enters
`COLDRT`, resets the BDOS stack and initialises the 20 × 4 LCD to clear
`CARD?`. It then calls `SDINIT` and `MOUNT`.
The waiting prompt permits card insertion or correction. Mount rereads
the container table rather than using earlier cached metadata.
[Appendix D](appendix-d-error-messages.md) gives causes and remedies.

The banner locates failure after earlier checks. RAM validation and
console initialisation precede it.
Missing required RAM instead prints `Tecos needs 64K RAM` on serial,
as
[Chapter 16](16-reset-and-boot.md#ram-before-the-workspace) explains.
`COLDRT` and `DIAG` use the BDOS stack before CCP entry. Both failure
jumps follow completed calls, leaving `DIAG` at that stack's top.

Recognised reset can preserve volume assignments through this retry.
`RSLCAP` saves the drive table in fixed-RAM `RSLBUF` at `0100h` before
cold clearing.
`MEMINIT` clears EXPAND 1 instead and mount reads metadata into its cache,
so the saved table survives entry to `DIAG`. [Chapter 16](16-reset-and-boot.md#retained-drive-selection)
explains the recognition and reselection conditions.

## The board diagnostics

Board diagnostics test assumptions that a card retry cannot establish.
MON-3, the TEC-1G monitor, remains in the ROM socket and loads them as
a RAM program. SD checks
run first because the recorded Tecos SD results so far come from a host
model whose card answers immediately without stalls. Physical checks
measure the waits a real card consumes.

The diagnostic includes the actual Tecos SD driver and PICO9918 probe.
Checks that need
wait counts repeat the driver's sequence using its primitives and bounds
rather than substituting a different wait policy.

## Building the program

The prepared checkout from [Chapter 27](27-build-the-rom-and-media.md)
builds diagnostics with:

```sh
npm run diag
```

`tools/diag.mjs` generates `diag/gen/config.asm` and `diag/gen/fmt.asm`
as generated build outputs, not tracked assembly inputs,
for version, serial delays and container fields. Serial timing uses the
ROM build's derivation. TAS then assembles `diag/diag.asm`.
Four outputs are written under `build/diag/`:

| File | Contents |
| --- | --- |
| `DIAG.HEX` | Intel HEX for `4000h`, the file MON-3 loads |
| `DIAG.BIN` | The same bytes as a binary image for `4000h` |
| `diag.d8.json` | The symbol map |
| `diag.json` | Version, image ID, SHA-256, size and memory use |

Layout checks protect the program during its own tests. `START` must
be `4000h`. Variables start at `1000h` and end by `3FFFh`. Code and
tables end below `7FFFh`, leaving a spare byte for PROTECT below `8000h`.
The image ID is
the first eight SHA-256 bytes calculated with its own field zeroed.
The build stores that ID and the first serial line prints it, tying a
log to its image.

MON-3 executes code and tables at its default `4000h` address. Variables,
block buffers and a 256-byte private stack occupy `1000h–3FFFh`.
Tests never write code or tables. RAM and PROTECT patterns use free RAM
after the stack and program, plus the `8000h–BFFFh` window. PROTECT
must first be disabled through MON-3.

## Loading and running

MON-3 loads `DIAG.HEX` by either of two routes:

- Over the FTDI port: set the terminal to 4800 baud, 8 data bits, no parity,
  2 stop bits and no flow control. Choose Intel HEX Load in MON-3's main menu
  and send `DIAG.HEX` as a plain text file. The digits show `PASS` when the
  load is good. If they show `FAIL`, set the terminal to wait a few
  milliseconds after each character or line and send it again.
- From a FAT32 card: copy `DIAG.HEX` to the card's root, fit the card and
  load the file through MON-3's Drive Access, Catalog (`Fn-F` in data entry
  mode). The card-selection prompt precedes all SD access, so you
  can then swap the FAT32 card for the Tecos card.

Execution starts at `4000h` with GO in MON-3 data-entry mode. The program
waits at LCD `Log on? GO=send` before any serial output, providing time
to enable terminal logging. GO then prints the header and requests the
test card. Another GO begins checks and AD returns to MON-3.

The initial SHAD check requires a short keypad-free interval. Keep off
the keypad until LCD row 2 changes from `Latch bit 0` to `SD1 MISO idle`,
under a second after GO. SHAD can expose ROM at `0000h`, making the
`0038h` and `0066h` vectors MON-3's. At later questions, GO continues and AD skips
or leaves. Matrix Enter and Esc provide the same controls. LCD rows 2,
3 and 4 display check, result and totals. Completion restores MON-3 latch
settings through monitor calls and returns.

## The checks

The checks run in a fixed order:

| Check | What it tests |
| --- | --- |
| SHAD | That latch bit 0 clear shows the ROM at `0000h–07FFh` and set shows RAM, as Tecos's boot expects |
| SD1 | The card's data line with the card deselected |
| SD2 | Card start-up along `SDINIT`'s path, with the tries each step used |
| SD3 | The most polls each wait used over 64 reads, against Tecos's bounds |
| SD4 | The card's capacity, maker and serial number and the agreement of its addressing mode |
| SD5 | Repeated reads of the same blocks, compared |
| SD6 | Read speed, timed by the DS1302 or by a stopwatch between two beeps |
| SD7 | A read-only container check that follows `MOUNT`'s steps, and the first block past the container |
| SD8 | The write test, described below |
| SD9 | Card removal and reinsertion as Tecos would see them |
| RAM | Free RAM and both EXPAND settings of the `8000h–BFFFh` window, which must hold different data |
| PROT | That PROTECT stops a write in `4000h–7FFFh` and its removal lets the write land |
| CLK | The CPU clock against one DS1302 second, with a `WARN` outside 2% of 4 MHz |
| VDP | The PICO9918, found by Tecos's probe, and its frame rate |
| LCD | The 20 × 4 LCD, by reading back two addresses |
| GLCD | The graphics LCD's busy flag |
| RTC | The DS1302's registers, read and not set |
| INT | IM 1 interrupts through MON-3's vector at `0892h` |
| KEYS | The code of each keypad and matrix key you press |

Each check prints one serial line: its name, a status, then `key=value`
fields. Other lines begin with `# `. The first line starts `TEC1G-DIAG` and gives
version, image ID, size and MON-3 stack pointer. The final `SUMMARY`
line gives four totals. The statuses are:

| Status | Meaning |
| --- | --- |
| `PASS` | The board did what Tecos relies on |
| `WARN` | It worked, with a figure worth checking, given in the line |
| `FAIL` | It did not. The line gives what was read |
| `SKIP` | Not run, with the reason in `reason=` |

SD3 reports the headroom in Tecos's SD waits. Any wait using more than
a quarter of its bound receives WARN. That card completed the operation
but used more of the available margin, leaving less room for slower
responses.

## The SD write test

The write test must exercise SDWRITE without deliberately addressing
stored volumes. SD8 uses the region SD7 established as
free. This starts immediately beyond the container and ends before the
card's last block. Blocks 0–7 and every volume block are excluded.

SD8 first checks the earlier results. SD2, SD5 and SD7 must pass, SD3
must pass or warn and SD4 must establish matching capacity and addressing.
Otherwise it writes nothing and reports SKIP with a reason.
Two further read-only checks must also pass
before confirmation:

1. Block 0 must read twice exactly as SD7 found it.
2. Each power-of-two block from block 8 to the card's end is read twice and
   compared with block 0. A card that ignores its high address bits, as fake
   cards do, reads one of them as block 0.

Writing requires explicit `8` then GO confirmation. AD or any other key
skips it. Holding AD during the test stops at the next block.
Every block is
read twice and saved before receiving the pattern. After pattern readback,
the saved bytes are restored with Tecos SDWRITE and checked, with up
to three attempts.

The address restriction cannot control a faulty card's internal mapping.
Undetected wrapping or remapping can send a free-region write to used
storage. Detected aliases are reported and the affected block restored.
A safe
card procedure is therefore required even with those checks:

1. Use a card you can lose, or save an image of the whole card first.
2. Write the Tecos starter image to it.
3. If the log shows `SD8 FAIL alias`, `SD8 FAIL restore-failed` or the note
   to restore the card from its backup, write the starter image or your
   backup back to the card before using it. Do not run Tecos on it first.

Reset or power loss during SD8 can leave the current block containing
the pattern. The backup must be kept until the run finishes.

<a id="what-the-diagnostics-establish"></a>

## Diagnostic evidence and limits

The model-test source checks the diagnostic's control flow and address
arithmetic; these citations are not new execution receipts.
`test/diag.test.mjs` executes it in Debug80 with a stub monitor. Every
case reaching SD8 checks that write addresses exclude blocks 0–7, the
container and final card block. It also compares blocks 0–7 and every
volume block afterwards. Fixtures include starter, byte-addressed, fake
and wrapping cards, writes redirected to block 3 and failed restores.
These source assertions concern modelled responses
and card state. They establish no physical-board result.

MON-3 in the socket also leaves Tecos power-on behaviour untested.
Reset overlay, cold boot, mount and console need a separate run with the
Tecos ROM fitted. The diagnostic does not check the PICO picture,
8 × 8 LEDs, speaker or status LEDs. SDREAD also leaves CRC bytes unchecked.

A reproducible board report includes the full serial log from
`TEC1G-DIAG` through SUMMARY, its image ID, card make and markings and
DIP switch settings. LCD or board observations absent from the log belong
with it. The resulting evidence applies to
that board, image and card.
