---
title: First session
parent: Tecos
nav_order: 1
nav_group: "Using the machine"
---

# 1. First session

<!-- Checked against Tecos 57a8c38b7f341433285e39c4bec14ecc486ffe26 (retained recovery baseline),
     ROM SHA-256 ac86ad233696d22a46b4f98a4119c53b718bfe89881952a08e9f92223f3fa1c3.
     Unprefixed source citations use this revision. Explicit historical
     prefixes retain their stated revisions. Host-model capture recipes and
     raw output/hash receipts are retained in Origo
     studies/p3-tec-os/evidence/book-recovery-core/ and
     studies/p3-tec-os/evidence/book-recovery-host/.
     The tool inputs are the pinned TAS host 3d16b30 and TED 02b63d8;
     Baza is the eee4ee6 payload; integration qualification is recorded
     separately. Source-derived excerpts are
     labelled separately from console captures. -->

The starter card contains programs you can use and source files you can
change. This session begins by finding those files at the command prompt.
You then build and run SAMPLE, a supplied program, before finishing with
your saved work written to the card.

## The prepared machine

The examples use a TEC-1G prepared with the Tecos ROM and starter card.
It has the required 32 KiB RAM chip in U9, the 4 MHz FAST setting and a
PICO9918 display.
The Matrix switch enables the matrix keyboard. The keypad non-maskable
interrupt (NMI) jumper is off. The display uses the TEC Compact font at
40 columns and 24 rows. [Appendix G](appendix-g-tec-1g.md) gives the hardware
preparation details.

The screen examples were captured from the host model, a software TEC-1G
with this configuration. Unused blank rows are omitted from the excerpts.

## The first prompt

Power-on starts Tecos and displays the system name. The two names below
it identify the card volumes on the drives:

<!-- Tecos 2d2696d, ROM 7a3727a2, starter card 00983ede: node tools/capture.mjs --board pico --screen. The PICO9918's 40-column screen; right-hand blanks and empty bottom rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>
```

A *volume* is a disk's worth of files on the card. SYSTEM is on
drive A and WORK on drive B. The final `A:SYSTEM>` is
the command prompt. It identifies drive A as the *current drive* and SYSTEM
as its volume. A file name without a drive letter refers to that drive.

The card's startup file runs `SHELL.SVC` and `GLCD.SVC` automatically.
The shell reads your command lines. The GLCD line is for an optional
graphics LCD. In this session it leaves the PICO9918 selected as the
*console*, the display and keyboard used for commands. You can begin typing at the final `A:SYSTEM>`. The separate
20 × 4 LCD also displays the system name and assigned drives.

## Files at the prompt

`DIR` lists the files on the current drive. To get this listing, type `DIR`
after the prompt and press Return. The prompt is already on screen, so it
is not part of the command you enter. The same session produced:

<!-- Tecos 2d2696d, ROM 7a3727a2, starter card 00983ede: node tools/capture.mjs --board pico --screen DIR. The PICO9918's 40-column screen after DIR; right-hand blanks and empty bottom rows omitted. -->
```text
A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>DIR

STARTUP.CMD      128
SHELL.SVC       3456
GLCD.SVC         896
TED.COM        16256
TBUG.SVC       11136
TBUG.HLP        4224
TAS.COM        11136
BAZC.COM       13824
BAZC.RTL       13568
MON3.SVC        3200
MRUN.COM         640
SAMPLE.ASM      4480
DIGTONE.INC     1024
TIMES.BAS        640
BAZ.COM        22272
15 files, 106880 bytes
1937408 free on A:SYSTEM
A:SYSTEM>
```

Each row after the blank line names a file and gives its size in bytes,
counted in whole 128-byte records. For example, the 11,116-byte TBUG.SVC
occupies 87 records and appears as 11,136 bytes.
A file name has up to eight characters and a type of up to three characters.
The listing shows them as you type them, separated by a full stop. In `SAMPLE.ASM`,
SAMPLE is the name and ASM is the type. The `.ASM` file contains source
text. A `.COM` file contains an executable program.

The supplied assembler, `TAS`, turns assembly source into an executable.
`TED` edits text files. `TBUG.SVC` is the debugger, and `TBUG.HLP` its help.
`BAZ` runs a BASIC program such as `TIMES.BAS` as you write it, and `BAZC`
compiles a finished one, using the library `BAZC.RTL`. The startup files are
`SHELL.SVC`, `GLCD.SVC` and `STARTUP.CMD`. Leave them as supplied for this
session. More programs and games wait on the card's other volumes, listed
under [More on the card](#more-on-the-card).

The totals below the files give their combined size and the free space on
`A:SYSTEM`. This is the same drive and volume shown in the prompt. WORK
on drive B starts empty, ready for your files.

## Correcting and recalling a line

A command runs when you press Return. Until then you can correct what you
have typed. `dir` and `DIR` perform the same operation. Shift supplies
capital letters and the symbols above the matrix keyboard's other keys.
Each press sends a character and holding a key does not repeat it.

Control keys use Ctrl with a letter. `^X` means hold Ctrl while pressing X.
These command-line actions let you correct a name or start again:

| Key | Action before Return |
| --- | --- |
| Backspace or `^H` | Removes the last character and erases it from the screen |
| `^X` | Erases the whole line being typed |
| `^U` | Discards the line, prints `#` and starts a new screen line |
| `^W` | Brings back the previous command and earlier ones on further presses |
| `^N` | Moves forward through recalled commands with an empty line past the newest |

Recall lets you repeat a command such as `DIR` after changing a file.
Return runs the recalled line. Before that you can remove its last
characters with Backspace or discard it with `^X`. The shell stores these
command lines and supplies `^W` and `^N` at the prompt. Other programs
have their own input rules. Bypassing startup in Chapter 8 leaves recall
unavailable, while the other correction keys still work.

A question mark after a command name can indicate a typing error. You can
enter the corrected command at the next prompt. `^C` at an empty prompt
starts a *warm boot*: the command processor restarts and displays the
prompt again.

## Drive A and drive B

A drive letter followed by a colon changes the current drive. `B:` selects
WORK and `A:` returns to SYSTEM. This screen follows the listing above
with both drive commands:

<!-- Tecos 2d2696d, ROM 7a3727a2, starter card 00983ede: node tools/capture.mjs --board pico --screen DIR B: A:. Full screen; trailing empty rows omitted. -->
```text
A:SYSTEM>GLCD.SVC

A:SYSTEM>DIR

STARTUP.CMD      128
SHELL.SVC       3456
GLCD.SVC         896
TED.COM        16256
TBUG.SVC       11136
TBUG.HLP        4224
TAS.COM        11136
BAZC.COM       13824
BAZC.RTL       13568
MON3.SVC        3200
MRUN.COM         640
SAMPLE.ASM      4480
DIGTONE.INC     1024
TIMES.BAS        640
BAZ.COM        22272
15 files, 106880 bytes
1937408 free on A:SYSTEM
A:SYSTEM>B:
B:WORK>A:
A:SYSTEM>
```

Selecting another drive affects lookup for a plain file name. It leaves
the files themselves in place. Returning to A selects the volume containing
SAMPLE and the assembler for the next command.

## Supplied source and a running program

`TAS SAMPLE` assembles the supplied `SAMPLE.ASM` into `SAMPLE.COM`.
The command needs only SAMPLE because TAS supplies the file types.
A completed assembly produces this message:

<!-- Tecos 2d2696d, ROM 7a3727a2, starter card 00983ede: node tools/capture.mjs --board pico --screen 'TAS SAMPLE'. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>TAS SAMPLE
SAMPLE.COM written

A:SYSTEM>
```

Assembly creates an executable while leaving the `.ASM` source available
for reading and editing. A later source edit takes effect in the program
only after you assemble it again.

The command `SAMPLE` loads and starts `SAMPLE.COM`. Its greeting and screen
size appear before it returns to the prompt:

<!-- Tecos 2d2696d, ROM 7a3727a2, starter card 00983ede: node tools/capture.mjs --board pico --screen 'TAS SAMPLE' SAMPLE. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>TAS SAMPLE
SAMPLE.COM written

A:SYSTEM>SAMPLE
Hello from Tecos.
Screen: 40 by 24
Back to the prompt.

A:SYSTEM>
```

SAMPLE reports the console dimensions, 40 columns by 24 rows. It also
writes `Hello from SAMPLE` on the separate 20 × 4 LCD, displays `123456`
on the digits and sounds a short speaker tone.

At the new `A:SYSTEM>` the program has finished. You can enter another
command or finish the session using the precautions below.

## Saved work before reset or removal

A program can accept a record into cache before it reaches SD. Ordinary OS
calls give queued data an opportunity to progress and required input attempts
to drain it. Cold reset and power loss still discard changes left only in RAM;
there is no timer that keeps writing while a program owns the CPU
(`0701241:docs/recovery.md:25-67`).

Finish the program and wait for the prompt before switching off, pressing
reset or removing the card. A running program may hold new changes
in memory between key waits.

After `Write pending`, the next prompt is not proof of preservation.
Failed acknowledged data remains in RAM even through warm boot. Resolve the
failure on the original initialised backend and await `Cache clear` before
reset. That notice does not close a file, repair rejected metadata, complete
browser storage or prove physical durability. Reinserting a card is not
permission to replay retained data onto it
(`0701241:docs/recovery.md:69-117`, `0701241:docs/recovery.md:206-222`).

Keep a separate copy of valuable work. [Chapter 6](06-cards-on-the-pc.md)
explains card copies and recovery and
[Appendix D](appendix-d-error-messages.md) explains the failure messages.

Save the file and exit an editor normally before this step. The prompt cannot
preserve edits that exist only inside the editor.

The card must be out of the TEC-1G before you change it on a PC. After putting
it back, press reset before using it again.

## More on the card

You can finish the first session after SAMPLE. The card holds four more
volumes. `CD ?` lists them, and `CD A:NAME` puts one on drive A. Each
carries the shell, TED, TAS and TBUG, so the prompt works the same on
every one. `CD A:SYSTEM` brings SYSTEM back.

| Commands | Result |
| --- | --- |
| `CD A:ASM`, `TAS DEMO`, then `DEMO` | Builds and runs a tour of the hardware on the LCD, the digits, the 8 × 8 LEDs and the PICO9918, until you press a key. [Chapter 12](12-use-the-boards-devices.md) describes it |
| `CD A:GAMES`, then `BOUNCE` | Runs a sprite game on the PICO9918. Tap W, A, S and D, or the arrow keys, to steer and Q to quit. [Chapter 3](03-build-a-basic-program.md) describes it |
| `CD A:GAMES`, then `CAVERNS` | Plays the Caverns adventure. `TYPE CAVERNS.TXT` gives the instructions |

`TED DEMO.ASM` on ASM opens the demonstration's source. The BASIC volume
holds the sources of BOUNCE and Caverns, and `BAZC BOUNCE` there compiles
the game again. [Chapter 7](07-choose-a-console.md) explains console
widths, for source lines wider than 40 columns.

Programs written for the TEC-1G's MON-3 monitor use a separate service.
First put the MON3 volume on A with `CD A:MON3`, then build the supplied
HELLO3.ASM with `TAS HELLO3 HELLO3.BIN`. `MON3.SVC` installs the service
and returns to the prompt, and `MRUN HELLO3.BIN` loads the binary you built
at 4000h and runs it under the service. HELLO3 prints four lines on the
20 × 4 LCD through MON-3's calls, then beeps:

<!-- Tecos a23d809, ROM 7a3727a2, starter card 9d223325: node tools/capture.mjs --board pico --lcd 'CD A:MON3' 'TAS HELLO3 HELLO3.BIN' 'MON3.SVC' '@start MRUN HELLO3.BIN' '@run 100'. The LCD's four rows, trailing spaces removed. -->
```text
MON-3 ON TECOS
LCD BY RST 10H
DIGITS BY RST 20H
KEY BEEPS, AD QUITS
```

HELLO3 then counts on the digits. A keypress sounds a beep and displays
its code on the right two digits. With the Matrix switch enabled, the
service reads the matrix keyboard, so Esc ends the program; with that
switch off, AD on the keypad ends it. Either returns to the prompt,
`A:MON3>`, with the service still installed for the next `MRUN`. The
starter supplies the source. The binary is the file you built above.
[Chapter 5](05-drives-and-user-areas.md) explains the service and its
reserved memory.

_The MON-3 screen was checked against Tecos `a23d809` on the starter card in the emulated TEC-1G, 2 December 2026._
