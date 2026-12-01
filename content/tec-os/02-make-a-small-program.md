---
title: Make a small program
parent: Tecos
nav_order: 2
nav_group: "Using the machine"
---

# 2. Make a small program

<!-- Checked against Tecos 57a8c38b7f341433285e39c4bec14ecc486ffe26 (retained recovery baseline),
     ROM SHA-256 ac86ad233696d22a46b4f98a4119c53b718bfe89881952a08e9f92223f3fa1c3.
     Unprefixed source citations use this revision. Explicit historical
     prefixes retain their stated revisions. Host-model capture recipes and
     raw output/hash receipts are retained in Origo
     studies/p3-tec-os/evidence/book-recovery-core/ and
     studies/p3-tec-os/evidence/book-recovery-host/.
     The tool inputs are the pinned TAS host 3d16b30 and TED 02b63d8;
     Baza is the qualified 5f6b58d payload. Source-derived excerpts are
     labelled separately from console captures. -->

You can keep the source for a program on the card and change it whenever
you need a different result. Here you create BANNER, a short greeting
program, in TED. After saving and building it you change the greeting
and run the new version.

## A new source file

The tools are on A and your new file goes on B. At the `A:SYSTEM>` prompt,
`A:TED B:BANNER.ASM` starts TED from A to edit BANNER.ASM on B. The drive
prefixes locate the tool and source separately. Return runs the command.

TED opens an empty editing area for the new file. Its last screen row
shows TED and BANNER.ASM. `L1 C1` is the cursor position, line 1 column 1,
and `*` marks unsaved work. Arrow keys move through the text. Backspace,
also written `^H`, removes the character before the cursor. These keys
now change the source text inside TED.

A semicolon begins a comment, explanatory text for someone reading the
source. Comments and blank lines produce no instructions in BANNER.COM.

This complete source fits the 40-column screen. Enter each line with
Return, including blanks and the final line. The instruction lines
begin with two spaces. Retaining those spaces and the comments beginning
with `;` keeps your file aligned with the positions used below.

<!-- The source the captures below assemble, put on B with tecvol put --text. -->
```asm
  org $0100

; Print one line to the console.
; Takes nothing. Returns to the CCP.
; Changes AF, BC, DE and HL.

START:
  ld de,MSG      ; Text for BDOS.
  ld c,9         ; $ ends the text.
  call 5
  ret            ; CCP warm boot.

MSG: db "Hello from Tecos",13,10,"$"
```

The final Return leaves the cursor at `L14 C1`. Blank lines count in
these positions even though they produce no instructions. The next step
uses line 14 to demonstrate a build error.

## A rejected build and its repair

A build translates source text into the program's bytes. An error stops
that translation and gives a position to repair. You can practise that
repair before creating BANNER.COM: type `BROKEN` at line 14 and press
Return. The cursor moves to `L15 C1`. `^S` saves BANNER.ASM and displays
`Saved` on the status row. A saved text file can still contain errors.

Fn+9 saves the source and builds it, with TAS for an `.ASM` file. On the
matrix keyboard Fn+9 is Fn with 9: hold Fn and press 9. Chapter 3 uses the
same key to compile BASIC source with BAZC. This
excerpt shows the rejected build before TED redraws its screen. The initial
screen-clear controls, leading blank line and final editor redraw are omitted:

<!-- Tecos 2d1e7054, ROM 04ab62be, starter card 48a9309f, TED b2f98bc: node tools/capture.mjs --card banner-broken.img --board pico --screen '@start A:TED B:BANNER.ASM' '@fn 9' '@run 400'. Console excerpt; terminal controls and editor redraw outside the selected span omitted. -->
```text
A:SYSTEM>A:TAS B:BANNER.ASM
BANNER.ASM:14:1: unknown instruction or directive

A:SYSTEM>A:TED
```

The error names BANNER.ASM at line 14 column 1. `BROKEN` is an invalid
instruction or directive. This first rejected build creates no BANNER.COM. TED reopens the source at the error. Its status row displays
`unknown instruction or directive` in place of the usual file position.

Left clears the message and moves the cursor to the end of the preceding
line. The status now reads `L13 C38`. Down moves to the end of `BROKEN` at
`L14 C7`. `^Y` deletes the cursor's whole line, and the cursor is at
`L14 C1`, the end of the file. The source is now the complete listing above.

`^S` saves the repaired text. Wait for `Saved` before `^Q` quits TED and
returns to `A:SYSTEM>`. The prompt's read attempts pending writes. After
`Write pending`, preserve RAM and resolve the original backend failure before
awaiting `Cache clear`. A prompt alone does not prove file closure or browser
preservation; cold reset discards pending data
(`0701241:docs/recovery.md:69-117`).

Reopening `A:TED B:BANNER.ASM` reads the saved file and starts at `L1 C1`
in this session. The deliberate extra line is gone. The corrected text
has survived quitting TED because it was saved on the card.

## The first successful run

Fn+9 now assembles the corrected source into BANNER.COM. TED then
reopens the source for further editing.

Fn+5, Fn with 5, runs the program. It builds the source first if the program
is out of date. The initial run
produced this complete console text before the editor redraw. The initial
clear-screen controls and leading blank line are omitted:

<!-- Tecos 2d1e7054, ROM 04ab62be, starter card 48a9309f, TED b2f98bc: node tools/capture.mjs --card banner-plain.img --board pico --screen '@start A:TED B:BANNER.ASM' '@fn 5' '@run 400'. Console excerpt; terminal controls and editor redraw outside the selected span omitted. -->
```text
A:SYSTEM>A:TAS B:BANNER.ASM
BANNER.COM written

A:SYSTEM>A:TED

A:SYSTEM>B:BANNER
Hello from Tecos

A:SYSTEM>A:TED
Press a key
```

`BANNER.COM written` confirms that assembly completed. BANNER prints the
greeting. The `A:SYSTEM>A:TED` lines are commands to reopen the editor.
TED combines its build and return commands on a line that the startup
shell executes in order. Each command has its own prompt. Chapter 13
explains this command chaining. At `Press a key` the output remains
visible until Space returns you to the source at `L1 C1`.

TAS also writes BANNER.TBG beside the other files on B. It holds the
program's labels, which the TBUG debugger reads. Keep the three BANNER
files together. This exercise uses the `.ASM`
file for editing and the `.COM` file for running.

![TED saves the source. TAS creates BANNER.COM and the CCP loads it at 0100h when you run it.](/images/tec-os/edit-build-run.svg)

## The printed line

The greeting is stored in the program alongside the instructions that
print it. TAS translates the instructions into bytes for the Z80 processor
and includes the message as data.

`org $0100` sets the program's start address to `0100h`, where Tecos
loads a COM program. The `$` prefix denotes hexadecimal in TAS source.
`START:` and `MSG:` are labels for positions in the assembled program.
START names the first instruction. MSG names the message bytes that follow.

Registers are small storage locations inside the Z80. `C` holds a byte
and `DE` is a register pair large enough for a memory address. `ld de,MSG`
loads the address of the message, leaving its text in memory. `ld c,9`
loads the number 9. The printing routine uses that number to select an
operation and DE to locate the text.

Programs call Tecos's console and file interface, the BDOS, through
address `0005h`. Here `call 5` invokes function 9 to print the text at DE.
Execution continues at the following instruction after the function
returns. The final `ret` ends BANNER through Tecos's command processor,
the CCP. Its warm boot displays a command prompt.

`db` includes literal bytes in the program. The greeting supplies character bytes. The following 13 and 10 end
the displayed line with carriage return and line feed. Function 9 stops before the `$` byte.
This `"$"` is a data character, unlike the hexadecimal prefix in `$0100`.
Changing the greeting requires keeping its quotes and final `,13,10,"$"`.

A BDOS call may change register values. BANNER needs no earlier register
values after printing because its next instruction returns to Tecos.

## A changed greeting

You can now change the text that BANNER prints. An arrow key clears a
status message and restores TED's position display while moving normally.
Left at the start of this file leaves the cursor at `L1 C1`.

<!-- Tecos 2d1e7054, ROM 04ab62be, starter card 48a9309f, TED b2f98bc: node tools/capture.mjs --card banner-plain.img --board pico --screen -- '@start A:TED B:BANNER.ASM' '@arrow DDDDDDDDDDDD' '@arrow RRRRRRRRRRRRRRRRRRRRRRRRR'. The editor status row shows L13 C26. With the Right sequence omitted it shows L13 C1. -->

From `L1 C1`, twelve Down presses reach `L13 C1`, the MSG line. Twenty-five
Right presses move to `L13 C26`, just before the quote after Tecos. Typing
`!` inserts it inside the quoted greeting. The cursor moves to `L13 C27`
and the `*` returns. Only this line changes:

<!-- The edited source's MSG line. -->
```asm
MSG: db "Hello from Tecos!",13,10,"$"
```

`^S` saves the new text. Fn+9 then rebuilds BANNER.COM from that text.

Fn+5 builds and runs the changed program. Its new greeting appears in
this separate capture. The initial clear-screen controls and leading
blank line are omitted:

<!-- Tecos 2d1e7054, ROM 04ab62be, starter card 48a9309f, TED b2f98bc: node tools/capture.mjs --card banner-edited.img --board pico --screen '@start A:TED B:BANNER.ASM' '@fn 5' '@run 400'. Console excerpt; terminal controls and editor redraw outside the selected span omitted. -->
```text
A:SYSTEM>A:TAS B:BANNER.ASM
BANNER.COM written

A:SYSTEM>A:TED

A:SYSTEM>B:BANNER
Hello from Tecos!

A:SYSTEM>A:TED
Press a key
```

Space returns to TED. Both the saved source and rebuilt program now
contain the exclamation mark. Saving source alone leaves the earlier COM
unchanged, which is why the edit needs another build.

## Saved source and the standalone program

`^Q` quits the editor. Wait for `A:SYSTEM>` before a reset or card removal:
the key read attempts pending data. After Write pending, resolve the original
backend failure and await Cache clear before reset; a prompt alone does not
prove file closure or browser preservation (`0701241:docs/recovery.md:69-117`).

A fresh machine with new RAM can read the edited source from the saved
card. `A:TED B:BANNER.ASM` displays the exclamation mark and twelve Down
presses reach MSG at `L13 C1`. This text was read from the file rather than
retained from the earlier editor session.

The executable can run independently after `^Q` and a successful
empty-prompt `^C`. `B:BANNER` runs it from B while A remains current,
without opening TED or assembling source. The final excerpt includes
the quit's preservation step, the standalone run and a final `^C`:

<!-- Tecos dce32c7, ROM ef07d734, starter card 00983ede: node tools/capture.mjs --card banner-edited.img 'A:TAS B:BANNER.ASM' '^C' B:BANNER '^C'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>A:TAS B:BANNER.ASM
BANNER.COM written

A:SYSTEM>^C
A:SYSTEM>B:BANNER
Hello from Tecos!

A:SYSTEM>^C
A:SYSTEM>
```

BANNER.ASM remains on the card, ready for another edit and build.

## Several statements on a line

The complete BANNER exercise uses a separate line for each instruction.
A more compact source layout is optional. TAS accepts several statements
on a line separated by a backslash, `\`. Thorium's `CHAIN.ASM`
demonstration used this layout on an earlier starter card. Its main part
can be entered in TED in the same way:

```asm
; Count five lines, numbered from 1.

START:
  ld b,5 \ ld c,'1'

; Keep the count and print "LINE ",
; then the line's digit. End the line,
; get the count back and go round
; again, or return to the CCP.

LINE:
  push bc \ ld de,TEXT
  ld c,PRINT \ call BDOS
  pop bc \ push bc \ ld e,c
  ld c,CONOUT \ call BDOS
  ld de,CRLF \ ld c,PRINT
  call BDOS \ pop bc
  inc c \ djnz LINE \ ret
```

Each `\` ends one statement and starts the next, so the first line of the
loop is `push bc` followed by `ld de,TEXT`. A label stands alone on its
line, as `START:` and `LINE:` do here, or begins the line. A label or an
`EQU` cannot follow a `\`. A comment still runs from the semicolon to the end
of the line. Lines as long as these take no comment of their own: the house
style keeps an inline comment to code that ends by column 18, so a comment
block above each label explains its group instead. Inside quotes a backslash is still an escape, as in `'\\'`
for the backslash character, and does not separate statements.

Both layouts assemble to the same bytes. On the earlier card,
`TAS CHAIN` wrote 43 bytes and `CHAIN` printed `LINE 1` to `LINE 5`.
The recommended layout has labels on their own lines. An instruction
line contains at most three statements, and a comment block above the
group explains it.

A line's code, before its comment, can be at most 128 characters long,
blanks included. A longer line is rejected, normally as `line too long` at
column 129, whether it holds one statement or several. A line much longer
than that can be cut by TAS's source window first and then gives the error of
its cut text, but it is rejected either way. A comment may be any length.

_TED cursor motion and the Fn+5 and Fn+9 excerpts checked against Tecos `2d1e7054` with TED `b2f98bc`, 29 November 2026. The standalone program transcript was checked against Tecos `8c12c9f` on 28 November 2026._
