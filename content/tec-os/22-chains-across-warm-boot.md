---
title: Chains across a warm boot
parent: Tecos
nav_order: 22
nav_group: "Inside Tecos"
---

# 22. Chains across a warm boot

<!-- Checked against Tecos faabc28 and its starter card on 5 December 2026; captures are rerun with scripts/recapture.py. -->

A command chain must preserve its next position while the program it
starts exits through warm boot. The CCP's scratch state is rebuilt at that
exit, so the shell stores the line and position in its resident pages.
The ROM separately retains function 47 input and its two control flags
outside the warm-clear boundary. Chapter 13 explains their use. Without
the shell, the ROM still accepts a replacement line but runs it as a single
command rather than a chain.

<a id="where-the-line-is-kept"></a>

## Retained command state

The first boundary is the memory cleared on exit. Warm boot calls
`CPMINIT` to clear CCP scratch and BDOS state from `CCPCLR` up to exclusive
`BDOSRME`. Continuation state must remain outside this span.

The shell retains up to 127 characters and a zero in `LTXT`. `LPOS`
points to the next piece or is zero when none remains. Nonzero `LCOND`
marks a piece following only `&` separators.
All three belong to resident shell pages outside the TPA. Ordinary
program use and warm boot leave them intact. `LORG` retains startup origin
as `FFh`, otherwise zero, and accompanies every piece.

The ROM buffer also survives because it precedes `CCPCLR`. Its 202 bytes
contain two 36-byte FCBs, capacity byte `CMDBUF`, count byte `CMDLEN` and
128 text bytes at `CMDTXT`. Each shell piece is
copied there for execution. Function 47 uses the same buffer to retain a
replacement line across the caller's warm boot.

Flags above the RAM BIOS table coordinate the retained copies. `CHPOS`
bit 0 marks a function 47 line in `CMDTXT`. Bit 1 marks cancellation of
the current line. `PRGCODE` retains the 16-bit result alongside this state.
`SHOWN` stores the shell
table address used for the prompt hook.

Cold boot deliberately removes this continuation. It clears the resident
workspace from `WSBASE` through the span ending at `WSEND`, including
`CMDTXT`, `CHPOS`, `PRGCODE` and `SHOWN`. It also removes service
registration. Reset therefore starts without a shell or retained line and
with a zero result. Startup
can install the shell again.

## The line and tail limits

Every input path uses the same text bound so the result fits program
argument storage. Typed shell lines allow 127 characters. Scripts and
startup retain their first 127. Function 47 requires zero within 128 bytes
and the shell copies at most 127 characters. After `LINE`, `SHLINE` also zeroes the final
ROM buffer byte.

A name consumes at least a character, leaving at most 126 tail characters.
`PREPPAGE` places the tail at `0081h` and appends zero. At maximum length
that zero occupies `00FFh`. Another character would overwrite the loaded
program at `0100h`.
Loading precedes argument preparation, so this bound protects existing
code. The independent load-drive byte at `0050h` lies below the tail.

## The next command source

Each prompt rebuilds the handoff from this retained state. `MAINLOOP`
restores the CCP stack and stores the drive at `0004h`.
With the hook installed, `SHLINE` sets `HFLAG`, passes `CHPOS` in A,
clears the flags and calls `LINE` with `DE` pointing to `CMDTXT`.
`LINE` switches
to the shell stack and processes sources in this order:

1. With bit 1 set, the rest of the line in hand is dropped: `LPOS` becomes 0.
2. With bit 0 set, the function 47 line in `CMDTXT` replaces the line in
   hand. Its first piece runs whatever the last command returned.
3. A remaining piece at `LPOS`.
4. The rest of `STARTUP.CMD`, once, when the shell was installed by the
   startup line.
5. The next line of an open script, `STARTUP.CMD`'s included.
6. A line read with BDOS function 10, with the history offered.

A startup line therefore completes its pieces before input advances to
the next file line. A program started during startup can supply function
47 input at the same priority. This example places three lines after
shell installation:

```sh
printf 'SHELL.SVC\nDIR *.CMD &TYPE STARTUP.CMD\nNOSUCH.SVC &CD\nCON\n' > startup.cmd
cp dist/starter.img start.img
node tools/tecvol.mjs put start.img A startup.cmd --text
```

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --card start.img. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>DIR *.CMD &TYPE STARTUP.CMD

STARTUP.CMD      128
1 file, 128 bytes
1933312 free on A:SYSTEM
A:SYSTEM>TYPE STARTUP.CMD
SHELL.SVC
DIR *.CMD &TYPE STARTUP.CMD
NOSUCH.SVC &CD
CON

A:SYSTEM>NOSUCH.SVC &CD
NOSUCH.SVC?

A:SYSTEM>CON
CON: TTY:
A:SYSTEM>
```

Successful DIR permits TYPE before the next startup line. Missing
`NOSUCH.SVC` makes its conditional CD disappear without an echo. The shell
then runs `CON` from the following line. Returning to file input depends
on `LPOS` becoming zero, regardless of the previous result.

The ROM's own startup line, the first, is echoed whole through BDOS
function 9, so a `$` ends that echo but not the line. The shell echoes each
later line whole after its prompt and each later piece at its own prompt,
with no `$` limit. The quiet
absent-device exception changes the result too: on this serial-only board,
replacing `NOSUCH.SVC` with `GLCD.SVC` would leave success and allow `CD`
to run. The ROM tests both the line's origin, which the shell passes back
as `FFh`, and the absent-device installation result before taking that
quiet path. Chapter 26 explains the full
startup and display rules.

## Finding and taking a piece

Initial parsing separates a new line from continuation. `LEAD` uses
`SKIPSB` to pass blanks and `!`, returning Z at the terminating zero.
Empty lines and separator-only lines therefore need no command. Leading
`&` would depend on an unrelated previous line's result. `LEAD` drops
that line and `BADW` reports the folded word as `&WORD?` with `FF00h`.

`SPLIT` finds the current piece and saves the next position before
execution. Starting at `HL`, it tracks the end of the last nonblank byte
in `DE`. Zero or `!` ends the piece. `&` ends it only after a space or tab.
Elsewhere it remains text. The splitter writes zero at `DE`, removing
spaces immediately before the separator.

It then skips the entire following run of blanks, `&` and `!`. Any `!`
makes the next piece unconditional. A run containing only `&` makes it
conditional. `LPOS` receives the next address and `LCOND` the condition,
or `LPOS` becomes zero at line end.

Echoing depends on which input has already been displayed. `LNRUN`
prints a prompt and the zero-ended piece for continuations and the first
piece of function 47 input. Typed input was echoed by function 10 and a
script line was echoed as a whole, so `FIRST` avoids a second echo.

The shell then classifies the piece. `BUILTIN` uppercases its first word
and checks COPY, DEL, SERVICES, CD, DIR, ECHO and PAUSE. TYPE, ERA, REN,
CON and UNLOAD go straight to the ROM. A blank or end must follow the
name. Otherwise
`SCRCHK` parses a file reference and opens type CMD as a script. Remaining
pieces reach `HAND`, which copies zero-ended text to the ROM buffer,
restores the CCP stack and returns origin to `SHLINE`.

At that point `LPOS` is already safe from the coming command. The ROM
uses its ordinary path: `MLSKIP` discards spaces and empty pieces, then
`MLTAKE` sets `ARGSTRT`, uppercases text and clears `PRGCODE`. A drive-only
piece selects its drive. `NOTDRIVE` dispatches built-ins, COM loads or SVC
installation.
Chapter 21 explains that execution path.

Arguments stop at the piece boundary. Built-ins read `ARGSTRT` and a
loaded program receives that piece's tail. Neither receives later pieces.

Program exit returns through the inherited word, a jump to `0000h` or
function 0. Successful warm-boot flushing permits the next `LINE` call to
resume `LPOS`. ROM built-ins return through `MAINLOOP` or `STARTED` and
reach the same call. Shell built-ins use
`CODED` to set function 108's result and return an empty ROM line. The
ROM adds the prompt newline and calls `LINE` again without clearing that
result.

## The result before the next piece

Conditional continuation must test the old result before the ROM clears
it. At `LN2`, nonzero `LCOND` causes function 108 with `DE = FFFFh` to
query the code. A high byte below `FFh` permits execution. With high byte
`FFh`, only low byte `FFh` permits execution. Thus `FF00h`–`FFFEh` fail
and `FFFFh` succeeds.

A failing code skips execution and echo but still requires splitting
the piece to locate its successor. The code remains unchanged, so another
conditional tests the same failure. A successor after `!` runs.
The ROM clears the code at `MLTK3` only
when taking a piece, giving a new program its initial zero.

BDOS function 108 reaches `FNRETC` directly from `BENTRY`, before the
ordinary function table. The entry saves `DE` in `PARAM`. `FNRETC` loads it
into `HL`, ANDs the two bytes and increments the result. Only `FFFFh`
produces zero. That query returns `PRGCODE` in `HL`, with `A = L` and
`B = H` through `RETWORD`. Every other argument stores the code and returns
zero through `RETZERO`.

All commands share `PRGCODE`. ROM stores occur in `FNRETC`, `MLTK3` and
`ERRGO`, with cold boot zeroing the workspace.
Shell `CODED` stores through function 108. A program leaving the value
unchanged therefore returns the zero established at piece entry.

`ERRGO` stores `RCFAIL`, or `FF00h`, before printing the error message.
`BADCMD` echoes the failed command or argument with a question mark and falls
through to that store.
`NO FILE` from `FILENO` and `FILE EXISTS` from REN both use `ERRGO`.
Missing programs, failed loads and
unsuccessful service installations reach `BADCMD` too. Startup's quiet
absent-device service path instead returns through `SVCOK` with the initial
zero. The shell's `BADW` prints its refusals in
the same form and sets `FF00h`. COPY's four error messages reach that
failure code through `ERRMSG`. A successful COPY ends through `BDONE`
with 0.

![The shell tests the previous result for an ampersand continuation. An exclamation mark permits continuation regardless of that result.](/images/tec-os/command-chain.svg)

## Cancellation instead of continuation

Cancellation removes the position needed for continuation. Clearing
`LPOS` leaves any text in `LTXT` unreachable by the next-piece check.
ROM code signals this through `CHPOS` bit 1 and the next `LINE` call
clears `LPOS`. BDOS `CHDROP` sets the flag
then jumps through RAM BIOS `BIOWBT`. Three
paths use it:

- `LINABRT` takes `^C` when function 10's input is empty. It prints `^C` before
  jumping. Within a nonempty line, the key is ignored. At the shell's prompt
  `LPOS` is already 0, so there is no pending piece to cancel.
- `CHKKEY` reads the key after a `^S` output pause. `^C` jumps to `CHDROP`. Any
  other resume key is consumed and output continues.
- `BDERR` takes the default disk-error path. `DISKMSG` prints `Bdos Err On`, the
  drive and the cause, then `GETCHAR` waits for a key. The exit jumps to
  `CHDROP`. Chapter 20 explains the four causes.

Function 45 can select a returned error instead. With `ERRMODE = FFh`,
`BDERR` returns `A = FFh` and `H` holding the error code from 1 to 4,
with no message. With `FEh`, it prints first and returns the same values.
Neither path sets the drop flag. The application can therefore handle the
error and leave its remaining pieces available. Warm boot clears `ERRMODE`
with the rest of the BDOS workspace, restoring the default for the next
program.

The listing pager is the ROM's and has its own cancellation path. At
`[more]`, `pgNewLn` reads a key with function 6 and erases the prompt. It
clears bit 5 with `AND DFh` then compares against `03h`, `1Bh` and `Q`. This makes `^C`, Esc, `Q` and `q` stop the listing. It also maps
`#` to `^C` and `;` to Esc. `^C` and `#` set `CHPOS` bit 1, so the next
`LINE` call clears `LPOS`. Esc, `;`, `Q` and `q` only stop, leaving the
next piece available.

Stopping output and dropping a line return the same carry-set result
through `pgPut`. DIR and TYPE finish through `STARTED` in either case.
Only `CHPOS` bit 1 determines whether
another command remains available.

Cancellation can also follow a program that already finished. CWBOOT
attempts a bounded complete pass, retaining failed acknowledged lines while
CHPOS cancels continuation. Write pending warns once per episode; Cache clear
follows its successful drainage. An otherwise unreported metadata-only failure
with no dirty retry gives Write error, not a recovered-write claim. The
operation's metadata error and queue notice remain distinct.

Dropping a line leaves its script open. With `LPOS` zero, `LINE` reaches
`NEXT` and reads the next script or startup line.
Reset removes the shell and other services and
clears workspace, so no line survives cold boot.

## A replacement line from function 47

Function 47 replaces continuation through a validated ROM-buffer copy.
`BENTRY` dispatches to `FNCHAIN`, which reads `CURDMA` twice: first to
validate and then to copy.

The validation loop counts 128 bytes in `B`. The first zero accepts the line.
The loop branches to `FNCHNO` on a CR or LF before the first zero or on
exhaustion of all 128 bytes without zero. That returns `A = FFh` through `RETA`
and restores the caller's stack. Neither `CMDTXT` nor `CHPOS` has been
written, so rejection leaves the original line available.

On acceptance, `FNCH2` copies exactly 128 bytes to `CMDTXT` with `LDIR`.
This includes text, its zero and all trailing bytes. It sets `CHPOS` to 1.
This copy finishes during the call, before the
next program can overwrite the caller's memory. The line can therefore
occupy caller memory that the next load will replace. `FNCHAIN` then jumps
through `BIOWBT`, the RAM BIOS warm-boot entry at `BF03h`. A program that
replaced that entry receives the call just as for other BDOS warm boots.

Acceptance ends the caller but does not guarantee execution. On a failed
warm pass, acknowledged data stays queued and CWBOOT writes 2 to CHPOS. That
clears the replacement flag, discarding both the shell's old continuation and
the supplied command. A pending notice does not change this rule or close an
unclosed file.

At the next prompt `SHLINE` passes bit 0 to `LINE`. The shell copies at
most 127 bytes from `CMDTXT` to `LTXT`, marks typed origin and starts at
`LEAD`. Its first piece runs whatever the calling program's code was and
its later pieces follow the rules above.
Register `E` selects no additional operation in this implementation. The
next command uses the drive from `0004h`, passed in `C` by
warm boot.

The copied line replaces the old text and position, removing every old
later piece. An empty replacement is valid because its first byte is zero.
`LEAD` finds no command and advances to startup, script or keyboard input.

Without a shell, replacement still works but splitting does not.
`MLBARE` reads and clears `CHPOS`. With bit 0 set, `MLCHN` echoes
`CMDTXT` to zero and executes the whole line. `TYPE X!TYPE Y` therefore
runs TYPE with tail `X!TYPE Y`.
