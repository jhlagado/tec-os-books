---
title: Numbered-service dispatch
parent: Tecos
nav_order: 24
nav_group: "Inside Tecos"
---

# 24. Numbered-service dispatch

<!-- Checked against Tecos c8683f8, ROM 7a3727a2, ABI 6.4. Unprefixed
     citations are to that revision's files; explicit prefixes retain their
     stated revisions. Routine sizes are label differences in that build's
     dist/tecos.d8.json. -->

Numbered calls let programs use ROM services without embedding routine
addresses. A call to `TEC_SVC` must find the selected routine while leaving
its register arguments intact. The dispatcher saves the pairs needed for
lookup on the caller's stack then removes them before entry
(`src/services.asm:29-73`). Programs, the CCP and resident routines can
therefore use the same call path without an argument buffer.

## From a number to a routine

The stable entry is `TEC_SVC`, a three-byte jump at `BF40h` in RAM. Boot
writes the JP opcode and points it at `SVCDSP` (`src/boot.asm:307`,
`src/boot.asm:338`). A resident service may replace the destination word to see
calls first and pass the rest on; boot and the release of a service's pages
restore it. The ROM's own table at `C003h` holds the signature `TNA`, ABI
version bytes 6 and 4, and at `C008h` the retired entry, three bytes that
return `TN_EBAD` with carry (`src/abi.asm`, `src/abi.inc`). The caller
supplies the number in `C` and arguments in `B`, `DE` and `HL`. Since `A`
carries no argument, dispatch can use it and flags immediately.

`SVCDSP` first sends three numbers straight to their routines: `TN_GLYPH`,
17, to `FNTGLY`, `TN_PARSE`, 18, to `PARSEFCB` and `TN_ASCII`, 21, to the key
translator. None touches the disk or the console, so none is a housekeeping
point. Every other call from outside the operating system then marks an outer
context and attempts one eligible line of queued writes on its private worker
stack; nested and busy calls inherit that context. An outer entry saves its
original return address in `APIRTPC` and substitutes `HKAPIRET` in the
caller's return word, adding no live handler word. Return balances the
context and stack and preserves the operation's results
(`src/services.asm:29-47`, `0701241:src/hk.asm:238-274`). A callback's
physical worker stack does not make BDOS reentrant.

The table has 28 entries, 0–27. `SVGO` compares `C` through `A` with the
exclusive bound `TN_COUNT`, 28. Numbers 28 and above reach `HWBAD`, which
loads `TN_EBAD` and falls into `HWERR` without altering `B`, `DE` or `HL`. The
result is status 1 with carry set and Z clear (`src/services.asm:48-51`,
`src/services.asm:101-113`). Retired numbers 1, 4, 5, 7, 8, 15 and 26 have
`HWSNO`, the same label, in the table, and return the same way.

Valid dispatch needs four temporary stack bytes. It pushes `HL` and
`DE`, doubles the service number in `DE` and adds that offset to `SVTAB`.
Twenty-eight address words occupy 56 ROM-data bytes (`src/services.asm:52-66`,
`src/tables.asm:113-170`). This routine table is separate from the table at
`C003h`.

The selected address replaces a saved word rather than requiring another
call frame. Dispatch loads the address into `HL` and pops argument `DE`.
`EX (SP),HL` exchanges the address with saved argument `HL`. `RET` then
consumes that address and enters the routine. The original arguments are
restored and only the caller's return word remains
(`src/services.asm:67-73`).

Result handling belongs to the selected service. Generic failure exit
`HWERR` preserves `B`, `DE` and `HL` as they reach that exit. It cannot
restore changes already made by a routine. `OR A` and `SCF` return nonzero
status with carry set. Ordinary success uses `XOR A` and `RET` for status
zero, Z set and carry clear (`src/services.asm:101-113`).

`FIND` and `LIST` instead return registry-specific results, including
generation in `A`. The ABI normally preserves `IX`, `IY` and alternate
registers. `MOUNT`, `UNMNT` and `DESC` may change `IX` and alternates. Other
register results must be taken from the selected service contract
(`src/abi.inc`).

The sizes below are this build's. They do not price a containing call that
can first perform queued writes or notices.

## The code behind the table

Service numbers group several implementation boundaries. The four hardware
calls, 0, 2, 3 and 6, the key translator, 21, and the character LCD's
operations, 22–25 and 27, are in `src/services.asm`. Volumes 9–11 use
`src/volsvc.asm`, explained in [Chapter 18](18-card-blocks-and-volumes.md).
`DRVR`, 12, enters `SVDRV` for the display-driver table from
[Chapter 17](17-console-paths.md). `FIND` and `LIST`, 13–14, enter the
registry in `src/loader.asm`, explained in
[Chapter 25](25-loading-and-removing-services.md). `SHELL`, 16, installs or
clears the prompt hook through `SVSHL`. `PARSE`, 18, is the CCP's name parser
and `PAGE` and `PRMPT`, 19 and 20, its pager and prompt
(`src/tables.asm:113-170`).

This 211-byte account covers dispatch, the generic exits and the four
hardware routines:

| Number | Name | Routine | Bytes |
| ---: | --- | --- | ---: |
| | dispatcher | `SVCDSP`, `SVGO` | 61 |
| | exits | `HWSNO`, `HWBAD`, `HWERR` | 5 |
| 0 | `INFO` | `HWSINFO` | 16 |
| 2 | `LCD` | `HWSLCD` | 41 |
| 3 | `VIDEO` | `HWSVID`, with `HWVREL` | 74 |
| 6 | `KEYS` | `HWSKEYS` | 14 |

Beside them are the key translator, 32 bytes, `FNTGLY`, 81, `SVDRV`, 35,
`SVSHL`, 36, the LCD operations 22–25, 58, and `HWSLSV` for 27, 113.

The digits, the speaker and the clock left the ROM at ABI 6.2, the joystick
and positioned text with them. Their routines are library code a program
assembles in: `DigScan` and `PlayTone` in `programs/DIGTONE.INC`, `RtcClock`
in `programs/RTC.INC`. The sections below describe them where they now
live.

## Stored state and the status LCD

The INFO handler inspects resident console and device state without probing
the devices. An outer call can first service pending SD data.
`INFO` returns `CONDEV` OR `VCLAIM` in `B`, `ROMVER` in `DE` and adjacent
`VWID`/`VHGT` in `L`/`H` (`src/services.asm:114-130`).
The dimensions occupy `BFEAh` and `BFEBh` near the workspace's upper end.

The returned bits describe different times. `CONDEV` holds what cold boot
found and what the console has since installed. Bit 3, once the clock's
cold-boot probe, is reserved and stays clear: `RtcClock` probes the clock each
time it is called. `VCLAIM` instead holds the current PICO9918 claim as bit 4,
`CDCLM`. INFO does not change the claim.

Status LCD output must also distinguish application text from recovery
text. `HWSLCD` first validates row `B` below 4, returning `TN_EBAD` before
writes otherwise. For row 3 it clears `CDWRD` in `CONDEV`, the mark for a
ROM recovery word (`b95b2a9:src/services.asm:141-151`). Later recovery-word cleanup
then leaves application text intact (`b95b2a9:src/loader.asm:924-943`).
[Chapter 26](26-startup-inside-the-ccp.md) explains the bottom-row use.

After validation, `LCDROWS` supplies the row address. `HWSLCD` sends it
then writes exactly twenty bytes from `HL`, advancing after each and
calling `LCDWAIT` before each character (`b95b2a9:src/tables.asm:50-51`,
`b95b2a9:src/services.asm:153-168`). Zero bytes count as output too. `LCDWAIT`
limits busy polling to 256 attempts, bounding the wait on an absent display
(`b95b2a9:src/lcd.asm:23-39`).

## Digits and sound on port 01h

Shared port wiring constrains both digit and sound output. Port `01h`
also carries serial transmission, whose bit 6 must stay high while either
routine changes other bits. Every `DigScan` and `PlayTone` write includes
`DGT_IDLE`, `40h` (`programs/DIGTONE.INC`). This avoids a false serial start
bit. The rule is why these routines were once the ROM's; they now keep it as
library code.

`DigScan` scans six patterns from `HL`, leftmost first. It starts `C` at
`20h` so only the leftmost select bit is set. Each pattern goes to
`DGT_SEG` before that digit is enabled through `DGT_PORT`. A `DJNZ` loop
starting with `B` at zero makes 256 turns, about 0.8 ms at 4 MHz.
The routine writes `DGT_IDLE` alone to turn the digit off, advances `HL`
and shifts `C` right. The scan ends when the select bit leaves the
register.

`PlayTone` starts its port value at `DGT_IDLE` and toggles bit 7 for each half
cycle. `B` supplies the delay count and `DE` the number of half cycles.
The loop copies `B` to `C`, counts it down and uses `C` again to save the
port value while testing `DE` for zero. Between successive loop toggles the
instruction cost is `16 × B + 51` T-states. `B` at zero makes 256 delay turns
because `DEC C` wraps to `FFh`. Zero half cycles return immediately. After a
nonempty tone the last port write is `DGT_IDLE`, leaving the speaker low and
the serial line high. [Chapter 12](12-use-the-boards-devices.md) uses both.

## Matrix rows and the joystick

Keyboard and joystick input share port `FEh`. For `IN A,(C)`, register
`B` drives upper address lines and a low bit selects a matrix row.
`HWSKEYS` starts at `BC = FEFEh`, complements each input byte, stores it
through `HL` then rotates `B` left (`src/services.asm:252-277`). Returned
1 bits consequently identify pressed keys.

`RLC B` also copies the old top bit to carry. The low select bit reaches
that position for the eighth read, after which carry is clear and the
loop ends. The buffer contains eight row bytes. The joystick is read with
`F7FEh`, the fourth select value in that scan, so it shares row 3. Its
service, `JOY`, is retired; a program makes the single read and complements
the byte itself, as Chapter 12's ROWS does.

## Clock transfers

`RtcClock`, in `RTC.INC`, validates the operation before accessing the clock.
Mode `B` must be 0 for read or 1 for write. Other values return `TN_EBAD`
without touching the clock. Each valid call probes the DS1302 seconds register
with `RTCHAS`. A byte below `60h` counts as a response, using the BCD seconds
range. This test does not validate every BCD digit. No response returns
`TN_ENODV` (`programs/RTC.INC`).

`RTCCMD` raises the enable line and enters `RTCWR` to send the command.
`RTCWR` shifts the byte in `D` out least significant bit first, setting
each data bit before raising the clock. A read uses burst command `BFh` to
read seven time bytes into the buffer at `HL`: seconds, minutes, hours, date,
month, weekday and year. Each read byte advances `HL`.

A write first calls `RTCPUT` with `8E00h` in `DE` to clear write protect.
It then sends burst command `BEh`, the seven bytes from `HL` and control
byte `80h` to turn protection on again. Both directions finish by taking
enable low.

## Display claims

A program using PICO9918 VRAM directly must prevent console drawing from
altering it. `VIDEO` records a claim for that interval. It first validates
`B` as 0 or 1 then requires `CDTMS` in `CONDEV`. Invalid mode returns
status 1 and absent PICO9918 returns status 2 before a claim is changed
(`src/services.asm:186-218`).

Claiming hides the cursor when `CONMOD` is `CMCRT` and stores `CDCLM`
in `VCLAIM`. `VTOWN` combines mode and claim,
returning nonzero only for a claimed PICO9918 selected as console
(`b95b2a9:src/term.asm:805-822`). Console drawing on that device stops while output
to another selected console can continue.

HWVREL returns when it finds no claim. Otherwise `HWVREL` clears
`VCLAIM` and checks `PIVEC`. Cold boot points it at `PIBLK` when the
PICO9918 responds and the Matrix switch enables the keyboard
(`b95b2a9:src/services.asm:217-225`, `b95b2a9:src/video.asm:18-24`, `b95b2a9:src/pico.asm:53-68`).
Zero leaves the chip in its program-configured state. A present table
supplies its fourth word, offset 6, for restoration through `VHLJP`
(`b95b2a9:src/services.asm:227-233`, `b95b2a9:src/video.asm:61-66`).

The restore routine reinstates the mode, font and displayed page. Release also
clears the screen and homes the cursor when the PICO9918 is the console
(`b95b2a9:src/pico.asm:201-277`, `b95b2a9:src/services.asm:234-241`). Warm boot calls `PIICLR`
and then `HWVREL` before `PZINIT`. `PIICLR` clears the tracked interrupt-enable
bit and writes register 1 with the chip's interrupt off, so the interrupt is off
before page zero is rebuilt. A restore during a claim keeps a tracked enable bit
that the program set through `PICOREG` (`b95b2a9:src/boot.asm:130-145`,
`b95b2a9:src/pico.asm:214-236`, `b95b2a9:src/pico.asm:326-362`, `b95b2a9:src/pico.asm:636-638`). A program's claim ends with its exit.

Positioned text is the console's. `PUTAT`, service 7, which wrote cells at a
row and column through the video driver, is retired. A program sends
`ESC [ r ; c H` and the terminal in `src/term.asm` moves the cursor; Chapter
12's PLACE does so.

## The ROM font

Display drivers share the ROM font through service 17, `GLYPH`. It writes a
character's eight rows into the caller's eight bytes at HL, top row first, and
returns HL advanced by eight (`6c31d32:src/abi.inc:229-241`). The ROM holds the
font packed in 384 bytes, four a glyph, two rows a byte, plus an eight-byte
`FONTW` table for the four glyphs that light a fifth column; `FNTGLY`
rebuilds the rows (`6c31d32:src/services.asm:528-613`, `6c31d32:tools/lib/font.mjs:40-76`).
Packing saves 376 ROM bytes over the 768-byte table, less the routine that
unpacks it.

The dispatcher tests for service 17 before anything else and jumps straight
to `FNTGLY`, as it does for PARSE and ASCII, so GLYPH is never a housekeeping
point. A driver drawing at
depth 0 cannot have the worker print through it in the middle of a draw
(`6c31d32:src/services.asm:27-41`). Service 15, `FONT`, which returned the old
table's address in ABI 5.1, now returns status 1.

The selected font is TEC Compact from `format/font5x7.txt`. The package check
verifies the selected font's identity (`b95b2a9:tools/lib/font-package.mjs:8-16`).

GLCD installation depends on service 17. `INIT` calls it first, for a space.
Before ABI 5.2 the number is outside the table and returns carry, and INIT
exits before probing the controller (`6c31d32:drivers/glcd.asm:59-66`).

## Space on the caller's stack

The hardware calls and GLYPH use the caller's stack and avoid BDOS calls.
Resident bytes such as `VCLAIM` and `CONDEV` hold their state. They can
therefore run from service INIT or inside a BDOS call without re-entering
BDOS. MOUNT and UNMNT are exceptions: both call function 37 and require
entry from outside an existing BDOS call. PAGE and PRMPT print through the
BDOS's console calls (`src/abi.inc`).

A stack bound counts additional space below the caller's return address.
This applies even when the caller is already using part of the BDOS or
CCP stack. Bounds in `abi.inc` include the dispatcher's temporary four
bytes despite their removal before routine entry. They are maxima rather
than measurements of every path. Service calls also preserve preceding
interrupt state.

KEYS and GLYPH each need at most four additional bytes, just the
dispatcher's saves, and ASCII two. INFO needs 6 and LCD 10. VIDEO's bound is
12 bytes, the largest hardware bound (`src/abi.inc`). A caller therefore needs
12 free bytes for a claim and four for a keyboard scan.

