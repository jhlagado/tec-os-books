---
title: Drives and user areas
parent: Tecos
nav_order: 5
nav_group: "Using the machine"
---

# 5. Drives and user areas

<!-- Checked against Tecos a23d809 (ROM 7a3727a2, starter card 9d223325)
     on 2 December 2026 for the drives, volumes, user areas and CD; captures
     rerun on Tecos c8683f8 with scripts/recapture.py, each beside its
     recipe. Source citations keep their stated revisions. -->

You can keep separate groups of files on the same card. A volume is a
complete disk of files, assigned to a drive letter, and `CD` chooses which
volume a drive shows. These locations affect file commands and
program lookup. A tool can therefore be available even when DIR omits it.
The final sections explain resident services, which occupy memory as
well as having a file on the card.

## Drive letters and volumes

The card contains a collection of volumes, also called its *container*.
Tecos can assign volumes to the drives the card asks for, and the starter
card asks for four: A, B, C and D. The letters are equivalent slots for
volumes, not separate cards. On the starter card SYSTEM is on A and WORK on
B, and C and D are empty. ASM, BASIC, MON3 and GAMES are on the card but on no
drive. The prompt `A:SYSTEM>` identifies both the drive and its volume.

`CD ?` lists the card's volumes, in the card's order, each with the drive it
is on:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs 'CD ?'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CD ?

SYSTEM      A:
WORK        B:
ASM
BASIC
MON3
GAMES
A:SYSTEM>
```

Every volume uses the 2 MiB G2M layout. WORK starts empty for your files.
SYSTEM, ASM, BASIC, MON3 and GAMES each carry the same core set, the shell,
TED, TAS and TBUG among them, so whichever of them is on A has the tools,
and each adds the files of its theme: ASM the assembly examples and include
files, BASIC the BASIC programs and compiler, MON3 the MON-3 service and
programs, GAMES the built games.
[Appendix E](appendix-e-container-format.md) describes the directory
layouts.

A drive letter followed by a colon selects that drive. The prompt changes
and a file name without a drive then refers to it. A file on another
drive can be named explicitly, as in `DIR B:` or `TYPE A:SAMPLE.ASM`.
Selecting a drive with no volume, or a letter past the card's drives, or
naming a file there, gives `Select`. This starter-card run selects B and
then uses E, past its four drives:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs B: '@start E:' '@key x' '@start DIR E:' '@key x'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>B:
B:WORK>E:
Bdos Err On E: Select
B:WORK>DIR E:

Bdos Err On E: Select
B:WORK>
```

The default error path waits for a key, `x` in this capture, then ends the
command with a warm boot. The prompt stays on B. The CP/M drive letters E
through P are accepted as names but have no Tecos drive and give this
error. Q and later letters are outside that range so `Q:` gives `Q:?`.
[Appendix D](appendix-d-error-messages.md) explains these messages and the
returned-error option for programs.

![Drive letters select volumes on the same card. CD D:GAMES assigns GAMES to D without moving its files.](/images/tec-os/drive-volumes.svg)

## User areas

CP/M gives every file a user area numbered 0 through 15, a way to keep
groups of files apart within one volume. Tecos stores the area with each
file, as CP/M does, but its prompt works in area 0 only. There is no `USER`
command and the prompt shows no area number. All the starter files are in
area 0.

A CP/M program can still select another area while it runs, and the files
it makes there stay apart from those in area 0. When the program ends, the
prompt is back in area 0. A file left in another area therefore cannot be
listed, erased or run from the prompt. In this example NOTES.TXT is in area
3 of WORK, put there from the PC with `tecvol put card.img B NOTES.TXT
--text --user 3`. Neither `DIR` nor `TYPE` finds it: DIR counts no file in
area 0, and TYPE says `NO FILE`:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --card build/area.img 'DIR B:' 'TYPE B:NOTES.TXT'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>DIR B:

0 files, 0 bytes
2076672 free on B:WORK
A:SYSTEM>TYPE B:NOTES.TXT
NO FILE
A:SYSTEM>
```

The PC tools reach every area: `tecvol dir` lists them all, and `--user N`
selects one for `get`, `put` and `era`, as [Chapter 6](06-cards-on-the-pc.md)
explains. To keep groups of files apart on the machine itself, use named
volumes. `CD` puts another volume on a drive, as the sections below show.

The system attribute is a separate property of a file. `DIR` omits system
files. A system file remains available to `TYPE` and other file commands
and a program command can run it. The attribute does not protect the file
against modification.

## Program lookup

A command that is not built in normally names a COM file. The search
begins on its explicit drive, or the current drive if none is named.

A name without a drive prefix can also find a tool on A. That search
begins only after the current drive has no matching file. At `B:WORK>`,
`TOOL` uses this order:

| Search | File |
| --- | --- |
| 1 | B: `TOOL.COM` |
| 2 | A: `TOOL.COM` |

An explicit drive restricts lookup to that drive. `B:TOOL` checks B
only. Loading from A also leaves the current drive unchanged. In this
capture, both `A:TAS` and plain `TAS` run
A's program and print its usage line. The prompt remains on B:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs B: A:TAS TAS STARTUP.CMD. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>B:
B:WORK>A:TAS
usage: TAS INPUT.ASM [OUTPUT.TYP]

B:WORK>TAS
usage: TAS INPUT.ASM [OUTPUT.TYP]

B:WORK>STARTUP.CMD
STARTUP.CMD?

B:WORK>
```

A bare name tries COM, then SVC, then CMD, and a built-in command keeps precedence over all three. An explicit extension selects that type:
`TAS.COM` selects `TAS.COM` but `TAS.TXT` produces `TAS.TXT?` before any COM
load. The shell treats an explicit `.CMD` as a script on the named or current
drive. Script lookup stays on that drive. B has no STARTUP.CMD in this example,
so its command fails. `A:STARTUP.CMD` would run A's script again.
Without the shell, `.CMD` produces a command error and cannot run a COM file
(`9428374:src/cpm/ccp.asm`, `9428374:docs/shell.md`).

SVC files follow the same search. A service command without a drive reads
the current drive and then A, so at `B:WORK>` plain `GLCD.SVC` installs
A's driver. `CON UC1` names A's driver explicitly when loading it. The resident-service examples
below explain installation and removal.

Lookup stops when a file is found but cannot load. A `TOOL.COM` too large
on B is not skipped for a smaller copy on A. An absent
file or an oversized program prints the command name with a question mark.
A card-read failure in the default error mode gives `Bad Sector` and ends
the command through the BDOS instead. It does not print that question mark.

The selected COM file loads at `0100h`. BANNER from Chapter 2 is on B,
so its plain name works at `B:WORK>`. At `A:SYSTEM>` it produces `?`
unless another copy is available there. `B:BANNER` selects the saved
file while leaving the current drive unchanged.
[Chapter 21](21-from-prompt-to-program.md) explains lookup and loading
inside the command processor.

## Changing a drive's volume

`CD` selects the volume whose directory a drive presents. It works in both
the bare ROM CCP and the shell. `CD NAME` puts the volume labelled NAME on
the current drive, A included. `CD D:NAME` puts it on
D and leaves you where you are. `CD` alone and `CD D:` show a drive's volume,
read from the card again. A volume is on at most one drive, so `CD` of a
volume already on another drive is refused and names that drive. To take a
volume off a drive, put another there. Every volume of the starter card has
the same size, so any of them fits any of its four drives.

This run assigns GAMES to D, displays that assignment and attempts to
put WORK on C before listing all volumes:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs 'CD D:GAMES' 'CD D:' 'CD C:WORK' 'CD ?'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CD D:GAMES
D:GAMES
A:SYSTEM>CD D:
D:GAMES
A:SYSTEM>CD C:WORK
WORK is on B:

A:SYSTEM>CD ?

SYSTEM      A:
WORK        B:
ASM
BASIC
MON3
GAMES       D:
A:SYSTEM>
```

WORK is already on B, so the third command fails. Naming a volume on
its existing drive displays it without another mount. An absent label
produces that name with a question mark. `CD?` indicates a name longer
than 11 characters, a drive beyond D or extra text after the name.
Each rejected command sets the failure return code and skips a following
`&` piece ([Chapter 13](13-results-and-command-chains.md)).

Tecos holds some recent writes in memory in its block cache. Before it
changes a drive, the mount writes them to the card. If a write fails, the
mount is refused with `CD FAILED` and the drive keeps its volume. The
same message means the drive has no slot, or one too small for the volume:
a card reserves slots only for the drives it asks for at cold boot ([Chapter 15](15-state-and-memory.md#allocation-vectors-below-the-workspace)).

`CD` changes assignments in memory while leaving the card header
unchanged. The next access rereads the changed drive's directory. A
change to the current drive immediately reselects it to use the new
volume. Each prompt reads the drive's label from Tecos's volume table in
memory, so a program using ROM mount calls is shown at the next prompt.
`CD` alone rereads the label from the card (`b95b2a9:docs/shell.md:142-198`).

### CD on drive A

The commands found on A follow its volume, and so does the shell's next
start. `CD A:ASM` puts the assembly volume on A, with the core tools and the
assembly examples in place of SYSTEM's BASIC compiler and MON-3 files. A
reset keeps the drives' selection, so a reset after `CD A:ASM` starts from
ASM, whose own `STARTUP.CMD` loads the shell as SYSTEM's does. `CD
A:SYSTEM` brings SYSTEM back:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs 'CD A:ASM' 'DIR /W' @reset 'CD ?' 'CD A:SYSTEM'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CD A:ASM
A:ASM>DIR /W
STARTUP.CMD  SHELL.SVC    GLCD.SVC     TED.COM      TBUG.SVC     TBUG.HLP
TAS.COM      SAMPLE.ASM   DEMO.ASM     DIGTONE.INC  RTC.INC      FILEREC.INC
HELLO3.ASM
13 files, 1932K free
A:ASM>
Tecos 0.1 for TEC-1G
A: ASM
B: WORK

A:ASM>SHELL.SVC

A:ASM>GLCD.SVC

A:ASM>CD ?

SYSTEM
WORK        B:
ASM         A:
BASIC
MON3
GAMES
A:ASM>CD A:SYSTEM
A:SYSTEM>
```

A volume on A without a `STARTUP.CMD` starts at the bare prompt, such as
`A:WORK>`, without the shell; `CD A:SYSTEM` and `SHELL.SVC` restore the shell there. CD preserves
the current drive. Power cycle restores the
card's default drive
assignments and startup. A `CD` in a script cannot change the drive the script
is read from: it is refused with `CD?`, and the script goes on.

## Volume and file protection

A volume can be read-only. Its files can be read and its programs can run but
creating, writing, renaming or erasing a file there gives `R/O`. A read-only
volume is never written behind. This property belongs to the volume so changing
its drive or warm-booting does not remove it. Chapter 6 explains how a prepared
card receives that flag.

A file's read-only attribute is separate. It prevents writing, renaming
or erasing that file and gives `File R/O`. It does not hide the file from
`DIR`. The system attribute controls that omission. The PC card tool can set
file attributes and a program can change them through the BDOS. TED checks
the attribute before it saves. A save over a read-only file shows
`Save failed 16` on its status row and keeps your text in the editor.

A program can also make the current drive read-only temporarily. The next
warm boot clears that temporary state. A volume
whose descriptor is read-only remains protected. In the default error mode
the `R/O` and `File R/O` messages wait for a key before ending the command.
[Appendix D](appendix-d-error-messages.md) gives the full error and recovery rules.

## The drives after a reset

An ordinary program exit retains the current drive, in user area 0.
Removing the current drive's volume makes the next prompt use A. Reset
starts on A in area 0, although the volume assignments may survive.

Cold boot rebuilds Tecos's working memory and clears the installed services,
open-file state, command history and cache. Changes held only in that cache
are lost. Writes already accepted by the card remain.
The drive assignments can be reconstructed from recognised Tecos state
left in RAM. Each assigned volume must still match a descriptor on the card
in location, size, geometry and flags and fit the drive's slot.

This run assigns GAMES to D and then resets. The boot banner and volume
listing show that D still holds GAMES:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs 'CD D:GAMES' @reset 'CD ?'. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CD D:GAMES
D:GAMES
A:SYSTEM>
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK
D: GAMES

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>CD ?

SYSTEM      A:
WORK        B:
ASM
BASIC
MON3
GAMES       D:
A:SYSTEM>
```

No saved drive assignment is applied if a required volume no longer matches
or a required slot cannot hold it. The card's header assignments then stand.
The same defaults apply when Tecos cannot recover its previous state.
A normal power cycle also loses the previous assignments.
[Chapter 16](16-reset-and-boot.md#retained-drive-selection) explains the
recognition test, interrupted cold boot and recovery from an interrupted
service installation.

A card changed on a PC needs a reset when returned to the board. Warm boot
retains cached card blocks and the drives' free-space state so it does not
reinitialise the card or discard those old copies. Only cold boot starts the
card again. Do not let Tecos and a PC write the same card at the same time.

## Programs and resident services

SAMPLE.COM and BANNER.COM run as *transient* programs. Tecos loads
the COM file into program memory and starts it. After it ends, the
command prompt returns and the program's code need not remain in memory.

An SVC file installs a *resident service*. Its code stays in memory
after installation and through later program exits. Reset or a successful
`UNLOAD` removes it. A service occupies whole 256-byte pages, reducing
the space available for programs. [Chapter 11](11-memory-for-programs.md)
explains this memory boundary.

The card contains four service files. `SHELL.SVC` reads command lines,
as in [Chapter 1](01-first-session.md). `GLCD.SVC` handles the graphics
LCD, `MON3.SVC` runs MON-3 programs and `TBUG.SVC` is the debugger. Startup installs the shell
and the driver if the graphics LCD is the console. The PICO9918
console is in ROM and needs no SVC file.

`GLCD.SVC` at `A:SYSTEM>` installs that driver. `GLCD` alone also installs
it when no GLCD.COM is found, because a bare name tries COM before SVC. A prefix can name the
drive explicitly, as in `A:GLCD.SVC` or `B:NAME.SVC`.

`SERVICES` lists installed services newest first, giving each name and
its page count. This command requires the shell. `UNLOAD` removes the
newest service if its removal is allowed. This run used both displays
with PICO9918 selected. Startup installed the shell but its `GLCD.SVC`
line installed no driver. Typing `GLCD.SVC` at the prompt then installed
the driver while leaving the PICO9918 selected:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --board pico GLCD.SVC SERVICES UNLOAD SERVICES UNLOAD SERVICES UNLOAD. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>SERVICES
GLCD 4
SHELL 8
A:SYSTEM>UNLOAD

A:SYSTEM>SERVICES
SHELL 8
A:SYSTEM>UNLOAD

A:SYSTEM>SERVICES
SERVICES?

A:SYSTEM>UNLOAD
UNLOAD?

A:SYSTEM>
```

The driver occupies four pages and the shell eight. The first `UNLOAD`
removed the driver, the newest service, and the second removed the shell.
`SERVICES` then had no shell to run it and became an unknown command. The
last `UNLOAD` had nothing to remove. `UNLOAD?` also appears when the newest
service cannot be removed. The command does not skip it to remove an older
service. Removal follows the reverse of installation order. A warm boot,
the restart after a program ends, retains the installed services. Reset
empties the list, and the startup file then installs the shell again.

A service can include an application that starts immediately after
installation. `SHELL.SVC` installs and starts its application, the
prompt. Repeating that command starts the installed copy without reading
the file again. `GLCD.SVC` and `MON3.SVC` only install. Typing `MON3.SVC`
again installs a second copy, and `SERVICES` then lists `MON3 12` twice.
Text after the name becomes the application's command tail, so an older
`MON3.SVC /E` line now only installs the service.
[Appendix J](appendix-j-command-reference.md) gives the rules.

A missing service file, a wrong format or a failed installation normally
prints the command name with a question mark. A fatal card-read error
instead ends the command with the BDOS's `Bad Sector` message.
A second graphics LCD driver cannot install over the first. In this
GLCD-console run, startup had already installed the shell and the driver:

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --board glcd GLCD.SVC SERVICES. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>GLCD.SVC
GLCD.SVC?

A:SYSTEM>SERVICES
GLCD 4
SHELL 8
A:SYSTEM>
```

Removing an active graphics LCD driver selects the PICO9918 if Tecos
started that console. Otherwise output returns to serial.
[Chapter 7](07-choose-a-console.md) has the full selection/removal example
and [Chapter 8](08-commands-at-startup.md) explains quiet startup results
for unavailable devices. Service authoring is in
[Chapter 14](14-write-a-resident-service.md) and installation internals
are in [Chapter 25](25-loading-and-removing-services.md).

## A MON-3 session

`MON3.SVC` runs programs written for the TEC-1G's MON-3 monitor. These
programs call monitor routines through restart instructions. HELLO3 in
[Chapter 1](01-first-session.md) is an example, assembled to run at `4000h`.
The service supplies MON-3's `RST 10h` calls while Tecos keeps the card,
the BDOS and the prompt. Its runner, `MRUN.COM`, loads a program and enters
it; MON3 and MRUN are on the MON3 volume, and SYSTEM and GAMES carry them
too.

`MON3.SVC` installs the service and returns to the prompt: it only registers
itself, so it costs no time until a program runs. Then `MRUN NAME` loads and
runs a program:

| Command | Effect |
| --- | --- |
| `MRUN NAME.BIN [ADDR]` | Loads the file in whole records at `4000h`, or at the hexadecimal `ADDR`, then runs it there |
| `MRUN NAME.HEX [ADDR]` | Loads Intel HEX at its records' addresses, or moves the lowest data address to `ADDR` keeping the gaps, then runs it from the lowest address loaded |

MRUN takes no start address from a HEX file and does not relocate absolute
operands when it moves bytes. A load must stay above page zero, outside
`0800h–0EFFh`, which holds MON-3's stack and workspace, and below the TPA's
top. A refused load, a wildcard or a file not found prints an error and
runs nothing; a card error while copying can leave part of an image.

Before it enters the program, MRUN activates the service: MON-3's low-memory
workspace is set as a MON-3 reset leaves it and `RST 10h` points at the
service, while `RST 30h` stays free for TBUG. The program runs on MON-3's
stack below `0880h`. When it returns or warm boots, Tecos clears the restart
slot and the prompt comes back with MON3 still installed, so the next `MRUN`
needs no reinstall. `UNLOAD`, when MON3 is the newest service, or a reset
removes it.

### MON-3 memory and limits

On the starter card, with the shell installed, `MON3.SVC` takes 12 pages:
the BDOS entry at `0006h` moves from `B100h` to `A500h` and program memory
falls from 45,056 bytes to 41,984. `SERVICES` lists it as `MON3 12`.

The service gives a program MON-3's `RST 10h` calls; MON-3's character LCD
calls go through Tecos's LCD services, so a debugger watching them sees the
modes they set. With the matrix keyboard fitted, the keyboard calls read it
as MON-3 does. Further legacy restart handlers are not yet provided.
`TBUG NAME.BIN ADDR` debugs a MON-3 program under the same service, and
`TBUG /S MON3 N` steps into the service's own entry N
([the TBUG book](../tbug/06-reference.md)).

The service cannot recover a program that hangs: the reset button is the
way out. A program that writes above the TPA's top, over the BDOS entry,
the allocation vectors and Tecos's workspace, can damage Tecos's disk
tables. Its messages are in
[Appendix D](appendix-d-error-messages.md#the-mon-3-session).
