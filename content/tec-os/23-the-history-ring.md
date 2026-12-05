---
title: The history ring
parent: Tecos
nav_order: 23
nav_group: "Inside Tecos"
---

# 23. The history ring

<!-- Captures rerun on Tecos c8683f8 (ROM 7a3727a2, starter card 9d223325)
     with scripts/recapture.py, each beside its recipe. Unprefixed source
     citations use Tecos 57a8c38 (the retained recovery baseline); explicit
     prefixes retain their stated revisions. Source-derived excerpts are
     labelled separately from console captures. -->

Command recall remains useful only if an old entry is complete. The
ROM keeps 96 bytes of history in its workspace, so new lines eventually
replace old text. If insertion cuts through an entry, the ROM clears its
remaining fragment before recall can reach it (`b95b2a9:drivers/shellio.asm:577-639`).
BDOS function 10 supplies the editing keys and calls the ROM's storage and
recall routines in `src/cpm/ccpterm.asm`. Before ABI 5.6 the shell,
`SHELL.SVC`, kept a 256-byte ring that the ROM reached through hooks. Now
`^W` and `^N` recall with or without the shell.

## A page of whole lines

History occupies `HistRing`, 96 bytes of workspace just below `CCPCLR`,
at `BD45h`. The build checks that it lies within one page
(`b95b2a9:drivers/shell.asm:789-796`). Each entry contains characters followed by
zero. Byte offsets `HistHead` and `HistPos` sit below the ring: the former
marks the next insertion and the latter the displayed entry's terminator
(`b95b2a9:drivers/shell.asm:710-731`). Insertion advances `HistHead` immediately past
the newest zero (`b95b2a9:drivers/shellio.asm:619-628`).

Wrapping uses the Z80 address low byte. The high byte stays
`HIGH(HistRing)` while `hstNext` steps `L` from the ring's last byte back
to its first and `hstPrev` steps the other way
(`b95b2a9:drivers/shellio.asm:583-584`, `b95b2a9:drivers/shellio.asm:619-624`). An entry
can cross that boundary. Numeric address order
therefore does not determine which command is older.

A zero at `HistHead` bounds the surviving history. Alongside the newest
terminator just before it, it forms an empty entry between newest and oldest.
Backward recall stops there instead of circling into recent text again
(`b95b2a9:drivers/shellio.asm:521-528`, `b95b2a9:drivers/shellio.asm:568-575`). The ring
must reserve this extra zero beyond its occupied entries.

Capacity is measured in bytes rather than command count. `DIR` needs four
bytes including its terminator. A line is kept only if it and its
terminator leave a zero free in the ring, so the longest kept line has 94
characters and needs 95 bytes. A longer typed line is not stored
(`b95b2a9:drivers/shell.asm:276-282`). A long command therefore displaces
more history than a short command.

The ring lies in the ROM's workspace in EXPAND 0, outside the TPA. The
history routines access ring bytes directly without bank switching.

## Lines from the prompt

Only prompt input should enter command history. Applications also use
function 10, so the CCP marks its own read with `HFLAG = FFh`. `SHLINE`
sets it for the shell's call and clears it after `LINE` returns, and the
bare prompt sets it before its own function 10 read
(`b95b2a9:src/cpm/ccp.asm:297-328`, `b95b2a9:src/ram.asm:235`).
With the shell, `LINE` reads typed input only after pending pieces, startup and script
input are exhausted (`b95b2a9:drivers/shell.asm:236-282`). That prompt read is
the only function-10 call with the flag set.

Return, LF or a full buffer completes function 10
(`b95b2a9:src/cpm/bdos.asm:418-466`). `LINDONE` writes the count to the caller's
buffer, reads `HFLAG` then clears it. A marked nonempty line goes to
`hstStore` (`b95b2a9:src/cpm/bdos.asm:647-667`). Empty input stores
nothing and later application input has history disabled.

Abandoning an empty prompt with `^C` bypasses that completion path.
Function 10 reaches `CHDROP` and warm boot before `LINDONE`
(`b95b2a9:src/cpm/bdos.asm:523-535`, `b95b2a9:src/cpm/bdos.asm:96-106`). The warm clear
removes `HFLAG`, preventing the abandoned read from enabling history in
a later program (`b95b2a9:src/boot.asm:402-407`, `b95b2a9:src/ram.asm:164-294`).

A typed chain is stored whole, including `!` and `&`. Taking its pieces
from shell memory causes no additional history writes. Function 47,
script and startup input also bypass the marked read
(`b95b2a9:drivers/shell.asm:176-234`, `b95b2a9:drivers/shell.asm:243-274`). Cold
boot starts with empty history because it clears the workspace, ring
included, and sets `HistHead` to the ring's start
(`b95b2a9:drivers/shell.asm:72-87`). The first accepted nonempty prompt line
creates the first entry.

History also preserves the typed case. `hstStore` runs before function 10
returns. The shell and the CCP fold command pieces afterwards (`57a8c38:src/cpm/bdos.asm:654-661`,
`57a8c38:drivers/shell.asm:426-429`, `57a8c38:drivers/shell.asm:498-518`). Recalling `con`
in this PICO9918 capture therefore retains lowercase text:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --board pico --screen con $'@start \x17'. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>con
CON: CRT:
A:SYSTEM>con
CON: CRT:
A:SYSTEM>
```

## Insertion and the oldest line

Before insertion, `hstStore` checks the length and validates the complete
incoming text. An
embedded zero would truncate recall, so finding one leaves the ring
unchanged (`b95b2a9:drivers/shellio.asm:593-596`, `b95b2a9:drivers/shellio.asm:641-644`).
Validation finishes before any new entry bytes are written.

The same pass avoids storing consecutive duplicates. `hstStore` starts
at the newest terminator, just before `HistHead`, and calls `hstStart`. A backward
scan stops when the preceding byte is zero, returning the first character
in `L` (`b95b2a9:drivers/shellio.asm:583-588`, `b95b2a9:drivers/shellio.asm:568-575`). For
an empty entry it returns the original offset.

The incoming bytes are compared with this newest entry. `C` counts
differences. A duplicate requires `C = 0` and a final offset, one past the newest
terminator, equal to `HistHead`, establishing equal contents and length (`57a8c38:drivers/shellio.asm:591-613`). A duplicate
keeps the existing entry. After two CON commands and `DIR *.CMD`, three
`^W` presses therefore reach CON then stop: only two entries exist.

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --board pico --screen CON CON 'DIR *.CMD' $'@start \x17\x17\x17'. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CON
CON: CRT:
A:SYSTEM>CON
CON: CRT:
A:SYSTEM>DIR *.CMD

STARTUP.CMD      128
1 file, 128 bytes
1933312 free on A:SYSTEM
A:SYSTEM>CON
CON: CRT:
A:SYSTEM>
```

Accepted text is written forward from `HistHead`, followed by zero. The
head advances beyond that terminator (`b95b2a9:drivers/shellio.asm:614-628`).
The new head can now lie inside an older entry. Recall would expose a
suffix of that command unless insertion also removes its remainder.

`hstStore`'s last loop removes the remainder by zeroing bytes from the new head until
it has cleared a byte that was already zero (`b95b2a9:drivers/shellio.asm:630-639`).
For a partly overwritten entry, that final zero is its terminator. If the
head already points to zero, cleanup ends after that byte.

Cleanup leaves both `HistHead` and the byte before it zero. These adjacent zeros
separate the surviving whole entries and stop backward scanning before
it wraps into newer text.

## The ROM's side

Before ABI 5.6 the ROM reached the shell's history through the shell
table, whose four words were `LINE`, `PAGE`, `HREC` and `HSTORE`
(`b95b2a9:drivers/shell.asm:61-64`, `b95b2a9:docs/shell.md:290-322`). The table now
holds `LINE` alone, and function 10 calls the ROM's own `hstRecal` and
`hstStore` (`b95b2a9:src/cpm/ccp.asm:330-340`).

The history routines run inside function 10 on the BDOS stack and make no
BDOS calls. The shell declares no BDOS stack use
(`b95b2a9:docs/shell.md:316-317`, `b95b2a9:drivers/shell.asm:32-43`).

## Recall in the line buffer

Function 10 recognises codes 23 and 14 as `^W` and `^N`, and the Up and
Down arrow keys as the same two
(`b95b2a9:src/cpm/bdos.asm:47-48`, `b95b2a9:src/cpm/bdos.asm:442-445`). `LINHIST` tests
the prompt mark. With `HFLAG` set it calls `hstRecal` with
the key in `C`. In ordinary program input those codes become characters
in the line buffer, matching CP/M 2.2 (`b95b2a9:src/cpm/bdos.asm:475-492`).

Recall starts after the newest entry. Before each prompt `MLREAD` sets
`HistPos` to `HistHead`, the empty entry (`b95b2a9:drivers/shell.asm:168-169`). `^W` walks towards
older entries and `^N` towards newer ones. Moving beyond the newest
selects empty input again.

Backward movement first calls `hstStart` on the displayed terminator.
`hstRecal` then steps to the previous terminator and tests the character
before it. Zero indicates the empty boundary and returns carry without
changing the current buffer (`b95b2a9:drivers/shellio.asm:514-529`). Another
`^W` at the oldest line therefore preserves any edits to that line.

Forward movement first compares `HistPos` with `HistHead`. Equality returns
carry because recall is already at the empty entry. Otherwise `hstRecal`
scans forward to the next zero (`b95b2a9:drivers/shellio.asm:531-541`). The zero
at `HistHead` follows the newest terminator, providing the empty line after
newest history.

Successful movement replaces editable input. `hstRecal` stores `HistPos`,
finds the entry start with `hstStart` and returns its address in HL
(`b95b2a9:drivers/shellio.asm:543-563`). The text stays in the ring and is
read there.

ROM `LINHR` calls `LINERASE` to retreat `LINPTR` and reduce `LINCNT` to
zero. Each character is erased through BIOS with backspace, space and
backspace (`b95b2a9:src/cpm/bdos.asm:672-675`, `b95b2a9:src/cpm/bdos.asm:614-633`,
`b95b2a9:src/cpm/bdoscon.asm:354-361`). `^X` uses the same erase routine
(`b95b2a9:src/cpm/bdos.asm:601-603`). `LINHC` then copies and echoes the recalled
text from the ring, stepping with `hstNext` and advancing pointer and count
until zero or capacity
(`b95b2a9:src/cpm/bdos.asm:681-700`). Normal editing resumes before Return.

After two typed commands, two `^W` presses and Return select CON in this
capture:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --board pico --screen CON 'TYPE STARTUP.CMD' $'@start \x17\x17'. Full screen; trailing empty rows omitted. -->
```text

Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CON
CON: CRT:
A:SYSTEM>TYPE STARTUP.CMD
SHELL.SVC
GLCD.SVC

A:SYSTEM>CON
CON: CRT:
A:SYSTEM>
```

The PICO9918 screen shows the final replacement after erasure. Serial
output would also contain the backspace and space bytes used during
replacement. `@start` sends its keys together with Return
(`57a8c38:tools/capture.mjs:102-106`) and shell notation `$'\x17'` supplies `^W`.

## Warm boot, reset and UNLOAD

Warm boot retains the ring because it lies below `CCPCLR`. `CPMINIT`
clears `CCPCLR` through exclusive `BDOSRME`
(`b95b2a9:src/boot.asm:402-407`, `b95b2a9:src/ram.asm:164-294`). `HFLAG` is cleared but
ring text and `HistHead` survive. The next prompt resets recall position
from that retained head.

Normal exit, function 0 and `^C` at an empty prompt all use warm boot
(`57a8c38:src/cpm/bdos.asm:216-221`, `57a8c38:src/cpm/bdos.asm:521-533`). Here, `^W` after
`^C` still recalls CON:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs CON '^C' $'@start \x17'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CON
CON: TTY:
A:SYSTEM>^C
A:SYSTEM>CON
CON: TTY:
A:SYSTEM>
```

Reset clears the workspace, ring included, and removes service
registration, including the shell. Cold boot sets `HistHead` to the ring's
start (`57a8c38:drivers/shell.asm:72-87`). The ring's first and last bytes are
both zero, establishing the empty boundary preserved by insertion. Recognised reset
retains only drive selection, so history is still lost. In this capture,
`^W` and Return after reset produce empty input:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs CON @reset $'@start \x17'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CON
CON: TTY:
A:SYSTEM>
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>
A:SYSTEM>
```

Recall begins at the empty `HistHead` entry and finds zero before any stored
command. `hstRecal` returns carry without replacing the empty buffer. Return
then completes empty input and produces another prompt
(`57a8c38:drivers/shell.asm:296-299`, `57a8c38:drivers/shell.asm:520-540`).

UNLOAD of the shell leaves the history in place. The ring is the ROM's
and the bare prompt sets `HFLAG` too, so `^W` and `^N` still recall at the
restored ROM prompt (`b95b2a9:docs/shell.md:270-274`).
