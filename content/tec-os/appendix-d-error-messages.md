---
title: D. Error messages
parent: Tecos
nav_order: 104
nav_group: "Reference"
---

# Appendix D. Error messages

<!-- Checked against Tecos faabc28 and its starter card on 5 December 2026; captures are rerun with scripts/recapture.py. -->

A failed command may have changed nothing or left part of a file written.
Recovery depends on where it stopped. The tables pair each printed message
with its cause and the action still available. They follow cold boot, the
diagnostic prompt, the LCD, the command processor and the BDOS, then block
cache and `CD` failures. Ordinary status lines have a separate table at the end.

In a message `d` stands for a drive letter, `n` for a decimal number, `NAME`
for a word from the command line, `LABEL` for a volume's label and `nn` for a
code in hexadecimal. The rest is printed as it stands. `tecvol` runs on a PC
and [Appendix F](appendix-f-tecvol.md) describes it. The board diagnostics
are a separate program that MON-3 loads, described in
[Chapter 28](28-diagnose-the-machine.md).

## Cold boot

Cold boot checks the RAM once before the banner. This message goes straight to
the serial port and Tecos then stops in a loop. It doesn't appear on a
display or on the LCD.

| Message | Cause | Remedy | See |
| --- | --- | --- | --- |
| `Tecos needs 64K RAM` | The bank window at `8000h–BFFFh` failed the RAM patterns or the bank probe did not find EXPAND 1 behind it. | Fit the required 32 KiB RAM chip in U9 and check the configuration, then reset. | [Appendix G](appendix-g-tec-1g.md) |

## The diagnostic prompt

A card that can't be started or mounted stops cold boot after the banner:

```text
No volume mounted, error nn
R retry>
```

The prompt uses the ROM PICO9918 console when the PICO9918 responded at cold
boot and the Matrix switch enabled the matrix keyboard. Otherwise it uses
serial. This is a switch-enable test, not a keyboard-presence probe.
The LCD's last row shows `CARD?`.
`R` starts the LCD, card and mount again. A corrected or newly inserted card
can therefore mount without reset. The key is echoed as typed and `r`
retries too. Any other key gives the prompt again.
[Chapter 28](28-diagnose-the-machine.md) explains the prompt.

Codes `01h` to `04h` and `0Bh` come from `SDINIT`, the start of the card:

| Code | Cause | Remedy | See |
| --- | --- | --- | --- |
|  | `CMD0` did not return idle reply `01h` in 10 tries. An empty socket gives this code. | Insert a card and press `R`. | [Chapter 18](18-card-blocks-and-volumes.md) |
|  | `ACMD41` did not return ready in 256 tries or `CMD55` returned an error bit. | Retry with `R`. If the fault persists, use another card. | [Chapter 18](18-card-blocks-and-volumes.md) |
|  | `CMD58`, which reads the addressing type from the OCR, failed. | Retry, then use another card if it still fails. |  |
|  | `CMD16` failed to set a standard-capacity card's block length to 512 bytes. | Retry, then use another card if it still fails. |  |
| `0B` | The `CMD8` reply echoed a voltage range other than 2.7 to 3.6 V or a check pattern other than `AAh`. | Use another card. |  |

Codes `05h` to `0Ah` are the SD card driver's codes for a block read or write.
They do not reach this prompt directly.
The driver stores them in `SDERR`, with no later reader in the ROM. A failed
table read during mounting becomes code `20h`. A failed BDOS transfer gives
a disk error; failed acknowledged warm-flush data remains queued with separate
pending/clear/error notices. The
`CD` command's refusals are in their own table below.

| Code | Meaning |
| --- | --- |
|  | The card rejected the command |
|  | No read data token arrived within 65,536 polls |
|  | The write response was not accepted, including no response within 16 polls |
|  | The card stayed busy for 65,536 polls |
|  | The block is 4 GiB or more into a standard-capacity card, rejected before any command |
| `0A` | A non-`FFh` byte other than the `FEh` start token arrived while waiting for read data |

These are polling bounds, not measured deadlines. Code 05 precedes block-data transfer. Codes 07 and 08 can follow
transmission of all 512 bytes so neither establishes rollback of a write.

Codes `20h` to `2Ah` come from the ROM's `MOUNT` routine, its check of the
container. The first check to fail stops the mount and no drive stays mounted.
[Appendix E](appendix-e-container-format.md#the-checks-and-their-codes) gives
every check in order and
[Chapter 18](18-card-blocks-and-volumes.md) explains them.

| Code | Cause | Constant |
| --- | --- | --- |
|  | Block 0 or an extension block of the volume table could not be read. |  |
|  | Block 0 does not begin with `TECOSVOL`. |  |
|  | The container's major version is unsupported. |  |
|  | The header or descriptor size is wrong or the applicable drives field exceeds 4. |  |
|  | The volume count is zero, above 8 for format 1.0 or above 127. |  |
|  | The header checksum or applicable extension-table sum differs. |  |
|  | Bad descriptor fields: zero id, invalid flags or geometry, length differing from its geometry or a zero/misaligned start. |  |
|  | A volume's exclusive end overflows 32 bits, exceeds the declared container or exceeds `800000h` on a standard-capacity card. That card's last addressable block is `7FFFFFh`, within its first 4 GiB. |  |
|  | A volume starts before the preceding volume's end. |  |
|  | A drive is invalid, exceeds the header's requested drive count or is assigned twice. |  |
| `2A` | No volume is assigned to drive A. |  |

`R` retries a read that failed with `20h`. A repeated read failure or a
structural fault requires inspection of the card. Preserve a copy before
changing it, following the procedure in
[Chapter 6](06-cards-on-the-pc.md#recovery-after-a-power-cut).

`tecvol verify` checks both container and directory faults. `get` validates
the container before extracting anything, so a failed container check
prevents a file read. It does not perform `verify`'s complete directory
check. `create` and `put`, or a starter recipe, can construct a fresh image.

The browser uses a high-capacity card model and rejects truncated images
before opening them. It therefore does not reproduce the standard-capacity
limit or Chapter 6's short-image failure through Open image. Other code
27 causes remain ROM checks, including end overflow and the declared
container bound.

## The LCD's words

A board without a terminal can still report a boot or display problem on
the 20 × 4 LCD. Tecos uses its last row for the two words below.
[Chapter 26](26-startup-inside-the-ccp.md#recovery-words-and-row-ownership)
explains when they are written and cleared.

| Word | Cause | Remedy | See |
| --- | --- | --- | --- |
| `CARD?` | Cold boot stopped at the diagnostic prompt. | `R` clears the LCD before retrying. A successful retry leaves the word cleared. | [Chapter 28](28-diagnose-the-machine.md) |
| `GLCD?` | `CON UC1` received a failure from loading or installing `A:GLCD.SVC`. Examples include a missing or invalid file, insufficient service space, a failed controller probe or a disabled Matrix switch. The old console mode is restored. A fatal BDOS disk error instead aborts the command before this path. | Check the file on A, board configuration and installed services. A successful GLCD load, a later console take or reset clears the ROM's word. Program text on that row has separate ownership. | [Chapter 26](26-startup-inside-the-ccp.md#recovery-words-and-row-ownership) |

## The CCP's failures

Each failure in this section sets the return code to `FF00h`. Under the
shell an `&` piece after it is then skipped, and a `!` piece still runs.
[Chapter 13](13-results-and-command-chains.md)
explains the code. COPY, DEL and SERVICES are the
shell's commands, and the shell prints its own refusals in the same form,
the word and a question mark.

| Message | Cause | Remedy | See |
| --- | --- | --- | --- |
| `NO FILE` | `TYPE` found no file or had no name. `ERA` matched nothing. `REN` found no old name. | Check the name and drive. A file a program left in another user area is not found from the prompt. | [Chapter 4](04-work-with-files.md) |
| `FILE EXISTS` | `REN` found the new name already on that drive. | Choose another name or erase the unwanted file first. | [Chapter 4](04-work-with-files.md) |
| `NO SOURCE` | `COPY` did not find its source on the specified drive. No destination has changed. | Check the name and drive. | [Chapter 4](04-work-with-files.md) |
| `CANNOT MAKE DEST` | `COPY` could not allocate the destination's directory entry. An old destination has already been erased. | Free directory space or copy to another drive. |  |
| `WRITE ERROR` | `COPY` received a nonzero sequential-write result, such as no free block or no entry for the next extent. It attempts to close the destination before printing this message. That close can also fail. A successful close preserves the records already copied. | Inspect or erase the partial destination, free space and copy again. |  |
| `CLOSE ERROR` | After reading the source, `COPY` received `FFh` from close because no directory entry matched the destination file control block (FCB). A fatal disk error aborts through the BDOS instead. | Inspect the destination and repeat the copy after correcting the cause. |  |
| `NO OVERLAY` | `COPY` or `SERVICES` could not read its code from the file the shell was installed from, on that drive and user area, or the file is another shell's. Nothing is copied. `DIR` in the same case runs the ROM's listing instead. | Put the loaded `SHELL.SVC` back, or reset so that the shell on the card is loaded. |  |

A host-model run of `COPY STARTUP.CMD B:NOTES.TXT` that changed the first
letter of the destination's name in the FCB just before the close printed
`CLOSE ERROR`. `NOTES.TXT` was then still listed on B, made but not closed.
This is a constructed failure, not a claim that ordinary copies have been
exhaustively tested.

### `NAME?`

The CCP prints the word it stopped at, up to the next space, with a question
mark and a blank line. For a program, a service,
`COPY` and `UNLOAD` the word is the command's own. Other built-ins normally
print the first argument even when a later argument was wrong. CON updates
that position when it starts parsing a separated width so a width error
names the width.
A missing required argument normally gives the question mark alone. TYPE
instead gives `NO FILE`.
[Chapter 4](04-work-with-files.md) has examples. Each row for a program or
service gives a distinct cause.

| Word or command | Cause | Remedy | See |
| --- | --- | --- | --- |
| A program's name | No `NAME.COM` was found on the named/current drive, nor `NAME.SVC` for a name given without a type. A command with no explicit drive can also fall back to A. An unsupported explicit type also produces this error before any COM load, so `PICO.DRV` cannot run `PICO.COM`. | Check the name and drive or use an explicit drive such as `B:NAME`. See the [old-card procedure](#a-card-from-an-older-tecos) for obsolete display files. | [Chapter 21](21-from-prompt-to-program.md) |
| A program's name | An ambiguous, empty, overlong or invalid name or a drive beyond P. | Correct the name. | [Appendix J](appendix-j-command-reference.md) |
| A program's name | The COM image would extend into the page containing the BDOS entry at `0006h`. | Remove a removable service with `UNLOAD` if that provides enough space or use a smaller program. |  |
| `NAME.SVC` | The file is missing or its load returns a failure before installation. A default-mode BDOS disk error instead prints its disk message and aborts through `CHDROP`. | Check the name, drive and card. A service named without a drive is also looked for on A, as a program is. | [Chapter 25](25-loading-and-removing-services.md) |
| `NAME.SVC` | The file lacks the service magic or format 4 or fails another loader check before `INIT`, such as size, entry, space, dependency, relocation or stack checks. A format-4 file is not rejected merely for its former `.DRV` type. | Use a matching service file. See the old-card procedure before replacing a whole card. |  |
| `NAME.SVC` | `INIT` returned carry. Failed cleanup can retain reserved pages without published records. | Check the board and `SERVICES` before retrying. |  |
| `GLCD.SVC` | Its controller did not respond, the Matrix switch disabled the keyboard, the UC1 table is occupied or the ROM's application binary interface (ABI) major version is not 6. These are INIT failures, not an exhaustive list of load failures. | Check the configuration and `SERVICES`. |  |
| `PICO.SVC` | An old driver passed a CRT table to `DRVR`, which accepts only UC1. | Remove its startup line. The ROM supplies the PICO console. |  |
| `NAME.SVC` | Record validation failed after successful `INIT`. The status is cleared so startup also prints the name regardless of INIT's returned `A`. | Check `SERVICES`. The cleanup outcome determines whether pages remain reserved. |  |
| `UNLOAD` | The newest service cannot be removed or none exists. Reasons include an active INIT/REMOVE, a mismatched top, a non-removable flag or carry from REMOVE. | Remove services newest first and investigate the retained service. | [Chapter 5](05-drives-and-user-areas.md) |
| `COPY` | A missing/ambiguous name, identical source and destination or text after the destination. The shell checks these conditions. Without the shell `COPY` is an unknown program name. | Give one source and a different destination with no further operand. |  |
| `ERA` | A missing, extra or invalid name. `DEL`, the shell's other name for ERA, fails on the same conditions with the same output. | `ERA NAME` or `DEL NAME`. |  |
| `&WORD` | A typed, script or startup line whose first piece starts with `&`. None of the line runs. | Remove the `&`: a new line runs whatever the last line returned. |  |
| `:WORD` | A piece starting with CP/M 3's `:` prefix, which Tecos does not provide. | Join the pieces with ` &` instead. |  |
| `NAME.CMD` | Under the shell: no such script in user area 0 of the named or current drive, a script named inside another script, or a script name with further pieces after it. With no shell an explicit `.CMD` is unsupported and produces this error before any COM load. | Check the name and drive, and run a script from its own line. |  |
| `REN` | Invalid `NEW=OLD` syntax, a missing/ambiguous name or two different explicit drives. | Put a drive on one name or the same drive on both. |  |
| `CON` | The device name is not TTY, CRT, BAT, UC1, PICO or GLCD, optionally followed by a colon, or the remaining text is invalid. CRT/PICO may take a separated width. | Use a supported name and width form. | [Chapter 7](07-choose-a-console.md) |
| `CON`, the width | An unsupported width after CRT/PICO or a width joined to the name. `CON CRT80` prints `CRT80?`, not `80?`. | Separate a width of 80, 40 or 32 with a space, as in `CON PICO 40`. |  |
| `CON`, the width | A width follows another device name. | Put a width only after CRT or PICO. |  |
| `CON`, the width | The ROM PICO console did not start or an active claim prevents the width change. | The PICO must respond and the Matrix switch must enable the keyboard at cold boot. Release a program's claim before changing width. |  |
| `DIR` or `TYPE` | Invalid or extra operands. TYPE also rejects a wildcard or an empty name part. With no operand TYPE gives `NO FILE`. | Use one filename for TYPE or one pattern for DIR. | [Chapter 4](04-work-with-files.md) |

The bad characters in a name are `<>,;:[]%|()/\`, from `BADCHARS`.

Startup suppresses an installation failure only when INIT returned `TN_ENODV`
and cleanup left nothing resident: `SVCRC` is 1 and `SVCRA` is 2. A missing
graphics controller can take that path. Startup registration while CRT is
active returns the same absent-device status so that line installs nothing
and prints nothing. With both displays and the matrix keyboard enabled, a
successful typed GLCD load keeps the active PICO console selected. It does
not select that console again.

A startup width line is also quiet when FIND returns no PICO console.
The typed equivalent prints the width with `?`.
[Chapter 26](26-startup-inside-the-ccp.md#startup-origin-and-quiet-results)
derives both conditions. The browser's missing-driver notice is a separate
host check, described in [Appendix I](appendix-i-web-page.md).

### A card from an older Tecos

Older cards hold their services in files of type `.DRV` and this ROM doesn't
load them. The CCP takes `GLCD.DRV` as the name of a program and prints it
with a question mark so a board with the graphics LCD keeps its console on
the serial terminal until a usable driver is installed and selected. A
responding PICO9918 with the Matrix switch enabled has its console from cold
boot without a card driver. The web page reports an old GLCD driver for a
GLCD display choice, as Appendix I describes.

New starter card on the web page or a new image from `npm run media`
replaces the card's contents. The other way keeps the card: rename
`GLCD.DRV` to `GLCD.SVC` and change `STARTUP.CMD` to match. That works when
the file's format, its second byte, is 4, the format this ROM loads. An older
card's `PICO.SVC` doesn't install under any name because the ROM's table no
longer takes a driver for the PICO9918. The retained historical recipe below
copies the starter card and adds two display drivers under the old type: a
historical `PICO.SVC` fixture and the card's own `GLCD.SVC`. Its startup file,
like an older card's, has no `SHELL.SVC` line. The recipe's
`test/fixtures/8f50c61/PICO.SVC` is not tracked in either the declared recovery
Git tree or source revision `b95b2a9`. Both Git trees instead track the 843-byte binary
`test/fixtures/e5154ad/PICO.SVC` as blob
`da08056ba88128bac6f3b79578b1ddea621dfd0e`. That verified ownership does
not by itself establish equivalence to the recipe's missing historical path.
Fresh reproduction needs that identity check. The retained transcript is not
a new execution result:

```sh
cp dist/starter.img old.img
node tools/tecvol.mjs put old.img A test/fixtures/8f50c61/PICO.SVC PICO.DRV
node tools/tecvol.mjs put old.img A dist/files/GLCD.SVC GLCD.DRV
node tools/tecvol.mjs era old.img A GLCD.SVC
printf 'PICO.DRV\nGLCD.DRV\n' > startup.cmd
node tools/tecvol.mjs put old.img A startup.cmd --text
```

The retained graphics-LCD host-model run starts without a shell. The ROM
runs only the first startup line and that line fails. Renaming does not make
PICO installable, so its next attempt still leaves no service installed.
GLCD installs and selects its console. `SERVICES` also fails because that
command requires the shell:

<!-- Tecos 57a8c38, historical: node tools/capture.mjs --card old.img --board glcd 'REN PICO.SVC=PICO.DRV' 'REN GLCD.SVC=GLCD.DRV' PICO.SVC GLCD.SVC CON SERVICES. Complete captured console transcript. -->
```text
TEC-OS 0.1 for TEC-1G
A: SYSTEM
B: WORK
C: PROJECTS

A>PICO.DRV
PICO.DRV?

A>REN PICO.SVC=PICO.DRV
A>REN GLCD.SVC=GLCD.DRV
A>PICO.SVC
PICO.SVC?

A>GLCD.SVC

A>CON
CON: UC1:
A>SERVICES
SERVICES?

A>
```

`STARTUP.CMD` still names the old files so the next board reset prints the
same failure until it is updated. A new first line of `SHELL.SVC`, copied
from a new starter card, puts the shell back. `ERA PICO.SVC` removes the old
driver. The new file comes from `tecvol put` on a PC or "Copy file to drive"
on the web page. A successful Power cycle preparation also removes display
lines of either type. The page checks the chosen driver and stages the
rewrite so missing/old drivers or protected/full storage can leave the
startup file unchanged.
A `GLCD.SVC` of an older format fails under the new name too, as
`GLCD.SVC?`. A matching copy from a new starter card or one put on the card
with `tecvol` replaces it.

## The BDOS's errors

The BDOS prints these messages when a disk operation can't be done at all.
Each starts a new line. By default the BDOS then waits for a key and ends the
program or command by warm boot with the rest of a chained line dropped,
whatever the key returned by input. An ordinary key retained during
message output can satisfy that wait. Output-time `^S` and `^P` still have
their separate console effects.
A program can take the errors itself with BDOS function 45. With `E` = `FFh`
the error returns with `A` = `FFh`, `H` the code in the table and no message.
With `FEh` the message is printed first and the error returns the same way.
Returning an error preserves the remaining chain. A sequential read or write
that returns an error leaves
the FCB on the record it didn't read or write. Every warm boot puts the default
back.
[Chapter 20](20-a-file-through-the-bdos.md#errors-returned-or-reported) explains them and
[Appendix A](appendix-a-bdos-functions.md#the-errors) lists them by function.

| Message | Code | Cause | Remedy | See |
| --- | ---: | --- | --- | --- |
| `Bdos Err On d: Select` | 4 | No volume on the drive, a drive past D or `?` in an FCB drive byte outside function 17. On warm entry the CCP falls back to A if the saved drive has no volume. | Mount a volume on a usable drive or select another. | [Chapter 5](05-drives-and-user-areas.md) |
| `Bdos Err On d: R/O` | 2 | A write, make, delete, rename or attribute change on a drive protected by function 28. Close instead succeeds without writing. | Warm boot clears temporary protection. Correct a program that protects a drive before changing it. |  |
| `Bdos Err On d: R/O` | 2 | A change to a volume marked read-only, including ERA, REN or COPY's destination. That volume is not written. | Use a writable volume. Its protection is an on-card property, reapplied at login. |  |
| `Bdos Err On d: File R/O` | 3 | Delete, rename or sequential/random write reached a read-only file. ERA, REN and COPY can reach this check. Earlier matching entries in a wildcard ERA remain erased. | Set attributes with BDOS 30 or extract the file with tecvol and put it back with --force and without --ro. The CCP has no attribute-setting command. |  |
| `Bdos Err On d: Bad Sector` | 1 | A data or directory transfer failed. ERA's earlier successful directory writes remain applied, including entries of the same file or earlier wildcard matches. The failing entry and later entries are not confirmed erased. A physical partial write can damage the failing card block. | Copy first and run tecvol verify on the copy. Inspect recoverable files and replace a persistently failing card. | [Chapter 6](06-cards-on-the-pc.md#recovery-after-a-power-cut) |
| `Bdos Err On d: Bad Sector` | 1 | A volume extends beyond the card and the card rejects the command. The ROM reports that rejection before transferring block data. The source of a host-model test checks that no image byte changes in this case. | Use a card large enough for the container or build a smaller container with create. | [Chapter 18](18-card-blocks-and-volumes.md) |
| `Bdos Err On d: Bad Sector` | 1 | A file's allocation map names a block beyond the volume. Login and delete skip that invalid reference rather than indexing outside the vector. Access to the block fails. | ERA can remove the damaged entry if the required directory writes succeed. Verify a copy before further changes. | [Chapter 20](20-a-file-through-the-bdos.md) |

<a id="write-lost"></a>

## `Write pending`, `Cache clear` and `Write error`

Failed acknowledged data now stays dirty and queued, including through warm
boot. Separate notices describe that queue without replacing an unrelated
operation's return registers:

| Notice | Meaning |
| --- | --- |
| `Write pending` | Once per failed-write episode while dirty retries remain |
| `Cache clear` | A previously reported episode's queue has drained successfully |
| `Write error` | An otherwise unreported failure has no dirty retry left, such as rejected metadata; not successful recovery |

Silent function-45 `FFh` mode defers reporting without losing the event.
An operation's metadata error is separate from the queue's episode state.

Warm boot cancels continuation on failed flushing but retains acknowledged data.
Rejected directory metadata is still dropped and cannot later be published by
queue retries. Cache clear is not file closure, repaired rejected metadata,
browser persistence or physical power-loss durability.

After Write pending, a prompt alone is insufficient. Resolve the original
initialised backend failure and await successful completion; cold reset still
discards pending RAM. Card reinsertion does not initialise or identify it and
Enter does not authorise replay onto a stranger.

## `Disk reset failed` and `Enter retries`

These words belong to the bootstrap recovery console after returned disk-reset
or saved-drive selection failure. Incomplete LOGINV/WARMV and command
continuation are cleared, while acknowledged data survives. No normal command,
shell LINE or program starts until disk defaults are valid.

Only CR retries reset. LF, ordinary keys and input Ctrl-C are ignored. Existing
Ctrl-S output pause followed by Ctrl-C remains the deliberate warm-boot escape.
Output/input can still attempt writes before Enter; the retry controls disk
reset, not every SD opportunity. No SDINIT occurs here. A cold-start line
buffered before saved-drive refusal waits and runs once after recovery succeeds.
This console is distinct from cold mount's diagnostic R retry prompt.

## `CD`

A failed `CD` leaves the drive's volume in place. Each rejection sets the
return code to `FF00h`, so a following `&` piece is skipped.
CD is a ROM
built-in and the CCP prints the messages below, with or without the shell.
Under the shell, the shell itself refuses a CD of the running script's drive.
[Chapter 5](05-drives-and-user-areas.md#changing-a-drive-s-volume) gives the
operator commands and [Chapter 18](18-card-blocks-and-volumes.md) explains
the volume services.

| Message | Cause | Remedy |
| --- | --- | --- |
| `CD?` | A name of more than 11 characters, a drive past D, text after the name or after `?`, or CD of the drive the running script is read from. A script goes on to its next line. | `CD ?` lists the card's volumes. In a script, put the volume on another drive. |
| `NAME?` | No volume on the card has that label. | List the labels with `CD ?`. |
| `NAME is on B:` | The volume is already on another drive. A volume is never on two drives. | Use that drive, or put another volume there first. |
| `CD FAILED` | The ROM's `MOUNT` service refused: the volume is too large for the drive's slot, or the flush before the change failed. Failed acknowledged data stays queued; notice reporting retains its own episode policy. | Choose a drive whose slot fits, or recover the card if a write failed. |

## TED's load error

The starter card's TED prints this
line and returns to the prompt when the file it is opening holds a byte it
rejects.

| Message | Cause | Action |
| --- | --- | --- |
| `EDIT error 03 Ln Cn` | The byte at that line and column is one TED rejects: a control other than tab, LF and a CR before LF, a byte from `7Fh` up, or a `00h` that is not part of a run filling the rest of the last record. Each byte counts as one column, a tab included. | Correct that byte on the PC and put the file again. A file that ends at its first `^Z`, or in `00h` filling the rest of its last record, opens without this error. |

## The MON-3 session

`MRUN.COM` prints these when it cannot run a MON-3 program under
`MON3.SVC`. [Chapter 5](05-drives-and-user-areas.md#a-mon-3-session) describes
the service and the runner. `MON3.SVC` itself only installs: a refused
install prints `MON3.SVC?` and sets FF00h, for the causes that
[Appendix J](appendix-j-command-reference.md#resident-services) gives for a
service.

| Message | Cause | Action | See |
| --- | --- | --- | --- |
| `MRUN name.BIN [hex address] or name.HEX [hex address]` | MRUN was given no file, or a line it cannot read. | Name a BIN or HEX file, with a hexadecimal load address if it should not go where its format puts it. | `tecos-mon3 d8b1666:src/mrun.asm:106` |
| `Install MON3.SVC with interface version 2 or later.` | No MON3 service is installed, or an older one is. | Type `MON3.SVC`, then the MRUN line again. | `tecos-mon3 d8b1666:src/mrun.asm:107` |
| `MON3 could not load the image at the requested address.` | The file is missing, holds a wildcard, has a bad HEX record, or would load into page zero, `0800h–0EFFh` or above the TPA's top. Nothing runs; a card error while copying can leave part of an image. | Correct the name, the file or the address. | `tecos-mon3 d8b1666:src/mrun.asm:108`, `tecos-mon3 d8b1666:README.md:28-40` |
| `MON3 could not activate RST 10h.` | Another handler holds the restart slot at `0010h`. | `UNLOAD` the service that holds it, or reset. | `tecos-mon3 d8b1666:src/mrun.asm:109` |
| MON-3's error display on the digits | The program called an `RST 10h` function the service does not provide. | Press a key. The call returns to the program as a key press would. | `tecos-mon3 d8b1666:README.md` |

## Lines that report no fault

The following lines report ordinary progress or request input. They do not
indicate a fault and need no recovery action.

| Line | Meaning | See |
| --- | --- | --- |
| `Tecos 0.1 for TEC-1G` | The cold-boot console banner. The LCD banner is `Tecos 0.1  TEC-1G`. | [Chapter 1](01-first-session.md) |
| `d: LABEL` | A mounted drive and volume at cold boot, with ` (read-only)` for a protected volume. LCD rows 1 and 2 show A and B without that suffix. |  |
| `n files, nK free` | The ROM's DIR, `DIR /W` under the shell: its listed-file count and free space. The singular is `1 file, nK free`. With nothing listed it prints `0 files, nK free`. | [Chapter 4](04-work-with-files.md) |
| `n files, n bytes` and `n free on d:LABEL` | The shell's DIR: the count and bytes of the files listed, and the drive's free bytes with its volume. | [Appendix J](appendix-j-command-reference.md#dir-and-type) |
| `[more]` | DIR or TYPE paused at a screenful. An ordinary key continues. Esc, Q, q and `;` stop the listing. `^C` and `#` also drop the remaining line because the comparison clears bit 5. The pager is the ROM's, so DIR and TYPE pause with or without the shell. |  |
| `ALL (Y/N)?` | ERA's or DEL's pattern is all wildcards. A line starting with Y or y confirms the erase, which is of user area 0's files. Other lines and Return alone cancel without failure. Confirming does not override file/volume protection or disk errors. |  |
| `COPIED nnnn` | COPY completed and closed its destination. The four hexadecimal digits count records. |  |
| `CON: TTY:`, `CON: CRT:`, `CON: UC1:` | The effective console after CON. An unavailable CRT falls back to TTY. A returned UC1 load failure leaves the previous mode. `CON: BAT:` is generated but discarded. | [Chapter 7](07-choose-a-console.md) |
| `NAME n` | SERVICES lists names and resident pages, newest first. SERVICES is the shell's command. | [Chapter 5](05-drives-and-user-areas.md) |
| `d:LABEL` from CD | The drive and the volume now on it, also when it was already there. `CD NAME` for the current drive prints nothing, since the prompt shows the volume. |  |
| `LABEL d:` from `CD ?` | One of the card's volumes and its drive, in the card's order. |  |
