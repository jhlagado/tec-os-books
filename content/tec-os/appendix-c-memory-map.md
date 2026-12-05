---
title: C. Memory map
parent: Tecos
nav_order: 103
nav_group: "Reference"
---

# Appendix C. Memory map

<!-- Captures rerun on Tecos c8683f8 (ROM 7a3727a2, starter card 9d223325)
     with scripts/recapture.py, each beside its recipe. Unprefixed source
     citations use Tecos 57a8c38 (the retained recovery baseline); explicit
     prefixes retain their stated revisions. Source-derived excerpts are
     labelled separately from console captures. -->

The same CPU address can select different RAM through the bank window.
Build-dependent addresses can also move when the system layout changes.
These tables identify the bank and build so program space can be
distinguished from resident storage.
[Chapter 11](11-memory-for-programs.md) explains program limits and
[Chapter 15](15-state-and-memory.md) explains resident state and its lifetime.

The address tables describe the `tecos` build at Tecos `faabc28`, whose ROM
SHA-256 is
`35345e46de097f10bdcafb9414c4553e1312bff8c86365b801b811d817aa2e7d`. It is the
one image for every board. The starter card reserves four equal 64-byte drive
slots and mounts SYSTEM on A and WORK on B. Its startup file installs the shell; table rows
that describe the bare allocation layout explicitly exclude services. The resident workspace
addresses come from `build/tecos/tecos.d8.json`. Other builds need their own
symbol files for build-dependent addresses.

## The CPU's address space

The 64 KiB CPU address space contains fixed RAM, a bank window and ROM
(`b95b2a9:src/layout.asm:1-7`):

| Addresses | Contents |
| --- | --- |
| `0000h–7FFFh` | Fixed RAM |
| `8000h–BFFFh` | EXPAND 0, replaced by EXPAND 1 while latch bit 2 is set |
| `C000h–FFFFh` | ROM |

At reset the first 2 KiB of ROM also appear at `0000h–07FFh`. The overlaid
jump enters `RSTENT` in ROM. Cold boot then sets latch bit 0 to remove the
overlay (`b95b2a9:src/reset.asm:1-13`, `b95b2a9:src/boot.asm:22-40`).
The starter card's layout with EXPAND 0 selected and no service loaded is:

| Addresses | Contents |
| --- | --- |
| `0000h–00FFh` | Page zero |
| `0100h–B92Fh` | Transient program area (TPA), 47,152 bytes |
| `B930h–BFFFh` | BDOS entry jump and resident workspace in EXPAND 0 |
| `C000h–FFFFh` | ROM |

Tecos writes the system latch at port `FFh` from its shadow at `0040h`,
`LATCHV`. The ordinary EXPAND 0 value is `01h`. With matrix Caps Lock on bit 7
is set, producing `81h`. Temporary EXPAND 1 accesses set bit 2 and restore the
shadow value afterwards (`b95b2a9:src/layout.asm:19-28`, `b95b2a9:src/abi.inc:302-305`,
`b95b2a9:src/layout.asm:64-69`, `b95b2a9:src/abi.inc:307-309`, `b95b2a9:src/keyboard.asm:130-137`,
`b95b2a9:src/cache.asm:24-44`). Warm boot writes `01h` before selecting its
resident stack (`b95b2a9:src/boot.asm:130-140`).

The word at `0006h` is the exclusive top of the TPA. Without a resident service
it points to a three-byte BDOS entry stub below the allocation vectors.
`ALVINIT` packs those vectors down from `WSBASE` and reserves the jump below the
lowest vector (`b95b2a9:src/boot.asm:540-638`). A format 1.1 card with a nonzero
drive count reserves a slot for each requested drive: 256 bytes when any volume
on the card is G8M, otherwise 64. Otherwise each mounted
drive receives `(DSM >> 3) + 1` bytes. A service lowers `0006h` to its first
page during installation. `PZTOP` is updated when its pages are committed
(`b95b2a9:src/loader.asm:337-350`, `b95b2a9:src/loader.asm:499-504`).

The card's drive reservations and installed services determine the remaining
program space:

| Card | Vectors | Word at `0006h` | TPA |
| --- | ---: | --- | ---: |
| Starter card, four reserved drive slots | 256 bytes | `B930h` | 47,152 bytes |
| Starter card with `GLCD.SVC` installed | 256 bytes | `B500h` | 46,080 bytes |
| Starter card after `STARTUP.CMD` installs `SHELL.SVC` | 256 bytes | `B100h` | 45,056 bytes |
| Starter card with `SHELL.SVC` and `GLCD.SVC` | 256 bytes | `AD00h` | 44,032 bytes |
| Two-volume reference, no drives field, no service | 320 bytes | `B8F0h` | 47,088 bytes |

The shell takes eight pages and `GLCD.SVC` four. The command history is the ROM's, in the CCP's block below (`Tecos 02c98077b680e789e5c9d6e5f8bc4cc1e09f6fe5:docs/memory-map.md:8-22`,
`Tecos 02c98077b680e789e5c9d6e5f8bc4cc1e09f6fe5:docs/compatibility.md:3-16`, `Tecos 02c98077b680e789e5c9d6e5f8bc4cc1e09f6fe5:docs/shell.md:23-31`).

Housekeeping preserves the bare/reference/shell TPA and public stack sizes
already allocated by recovery. Its private worker's refusal account is 28+12+2
=42/56, limited to the stated hook/synthetic-RETN scope; it grants no general
BDOS reentry permission (`0701241:docs/services.md:312-345`).

## Current stock PICO observation

A stock PICO run of the `faabc28` build with the eight-page shell reads `PZTOP` and
the word at `0006h` with no resident service and at the shell's
input. They agree at each observation:

| Observed state | Exclusive top | TPA bytes |
| --- | --- | ---: |
| No resident service | `B930h` | 47,152 |
| SHELL resident after startup | `B100h` | 45,056 |
| After the shell's `DIR` command | `B100h` | 45,056 |

These are read-only host-model observations. The PICO console is supplied by
ROM; the echoed GLCD startup attempt does not leave GLCD resident in this
measured state. `DIR` builds its table of names in the program area while it
runs and gives the boundary back unchanged. No new stack-depth or interrupt-hook allowance is inferred from this
table.

## The ROM

The ROM of the `faabc28` build occupies these ranges:

| Addresses | Bytes | Contents |
| --- | ---: | --- |
| `C000h–C002h` | 3 | Reset jump, `JP RSTENT` |
| `C003h–C00Ah` | 8 | ROM table |
| `C00Bh–C527h` | 1,309 | Read-only data from `ROMDATA` up to `ROMCODE`, including the packed `FONT` at `C20Ch–C38Bh` |
| `C528h–FF13h` | 14,828 | Code |
| `FF14h–FFFFh` | 236 | Unused |

That is 16,148 of the 16,384 bytes (`faabc28:docs/memory-map.md:25-33`).

In the historical `57a8c38` ROM account, the CCP's five files occupy
`DBB8h–E572h`, 2,491 bytes, from `CCPBAS`. The
BDOS's six files follow at `BDOSBAS`, `E573h–F34Dh`, 3,547 bytes (`57a8c38:src/rom.asm:31-41`).

The ROM copy of the BIOS jump table is data at `BIOSBAS`. Cold boot copies
its 17 jumps to `BF00h`. Calls use the RAM table, whose entries can be
replaced by resident hooks. Warm boot leaves that table intact
(`b95b2a9:src/tables.asm:9-31`, `b95b2a9:src/layout.asm:99-100`,
`b95b2a9:src/boot.asm:108-111`).

## Page zero

These fixed addresses identify the current page-zero contracts
(`b95b2a9:src/layout.asm:44-69`, `b95b2a9:src/abi.inc:307-309`, `b95b2a9:src/console.asm:54-65`):

| Address | Contents |
| --- | --- |
| `0000h` | `JP BF03h`, warm boot through the RAM BIOS table |
| `0003h` | IOBYTE. Tecos applies its console field in bits 0 and 1 |
| `0004h` | Current drive in bits 0–3. Bits 4–7, CP/M's user number, are zero |
| `0005h` | `JP` through the word at `0006h`, to the BDOS entry jump or lowest service page |
| `0008h–0037h` | Restart vectors 1–6. Warm boot and service-page release set each to seven zeros followed by `RET`, whatever it holds |
| `0038h` | Restart 7 and mode 1 interrupt entry. Defaults to `EI`, `RETI` unless a qualifying `JP` remains |
| `0040h` | `LATCHV`, the system latch shadow |
| `0041h–004Fh` | Unused by Tecos. A `MON3.SVC` session holds them while it runs and gives them back at `EXIT` or warm boot |
| `0050h` | Load-drive byte. 0 means current drive, 1 means A and so on |
| `005Ch` | First default file control block (FCB) |
| `006Ch` | Second FCB, overlapping the first FCB's last 20 bytes |
| `0080h–00FFh` | Command tail and default DMA buffer |

Cold boot clears page zero. `PZINIT` writes the entry jumps and stub at cold
boot's end and on each warm boot. It leaves `0003h` and `0004h` unchanged
(`b95b2a9:src/boot.asm:52-59`, `b95b2a9:src/boot.asm:114-148`,
`b95b2a9:src/boot.asm:304-319`). At `0038h` the restart sweep preserves the three bytes of
a qualifying jump and clears its remaining five bytes. A target equal to `PZTOP`
does not qualify. The default `EI`, `RETI` sequence at `0038h` is written only
when no qualifying jump remains there (`b95b2a9:src/boot.asm:336-386`).

A service may claim only restart 7. Service-page release clears the first
byte of `0038h` when the service claimed it, before the sweep. Successful unload and failure cleanup that releases the
pages both use this rule. A failed `INIT` can retain its pages when a BIOS
hook still targets them so failure alone does not imply slot release
(`b95b2a9:src/loader.asm:97-126`, `b95b2a9:src/loader.asm:436-475`,
`b95b2a9:src/loader.asm:520-540`).

The CCP records the drive byte for its command prompt. Before program
launch it writes both FCBs, then the command tail and default DMA address, then
the load-drive byte (`b95b2a9:src/cpm/ccp.asm:352-370`,
`b95b2a9:src/cpm/ccpcmd.asm:392-440`, `b95b2a9:src/cpm/ccp.asm:488-520`). The
second FCB reaches `008Fh` so tail publication follows FCB parsing.

CP/M reserves `0040h–004Fh` for BIOS scratch. Tecos uses only `0040h`
there. It is the resident state byte read while EXPAND 1 hides the upper
workspace. Cold boot leaves the other 15 bytes zero. A `MON3.SVC` session
holds them while it runs: the latch stub its restarts pass through, GO's
return and a `RETN`. It gives them back at `EXIT` or warm boot. Console
state is above the RAM BIOS table (`b95b2a9:src/layout.asm:64-69`,
`b95b2a9:src/abi.inc:307-309`, `b95b2a9:src/ram.asm:428-445`, `b95b2a9:docs/memory-map.md:34-41`).

## The resident workspace

The tables below separate resident fields by subsystem. The clearing column
identifies which boot sweeps reach each field. A retained field can still
be overwritten by another routine.

| Addresses | Bytes | Contents |
| --- | ---: | --- |
| `B930h–B932h` | 3 | BDOS entry jump, `JP BENTRY` |
| `B933h–BA32h` | 256 | Four 64-byte allocation-vector slots |
| `BA33h–BC18h` | 486 | Cache flags, BIOS disk state/buffers, PICO console block, mount scratch, terminal and LCD state and the loader's failure result |
| `BC19h–BC48h` | 48 | BIOS stack |
| `BC49h–BE6Ch` | 548 | CCP state, drive labels, pager, command history and stack |
| `BE6Dh–BEFFh` | 147 | BDOS state and stack |
| `BF00h–BF32h` | 51 | RAM BIOS table, 17 jumps |
| `BF33h–BFFFh` | 205 | SD, cache, `TEC_SVC`, keyboard, display, loader, startup, chain and console state plus remaining mount scratch |

The build places `WSBASE` so that the lower workspace ends immediately before
`BF00h`. Its upper span starts after the 51-byte RAM BIOS table at `BF33h`
(`b95b2a9:tools/build.mjs:218-248`, `b95b2a9:src/ram.asm:301-303`).
These spans have fixed addresses across cards. The allocation vectors below
`WSBASE`, at `BA33h`, vary with the card.

Cold boot clears the workspace from `WSBASE` up to but excluding `WSEND`.
Warm boot saves `PENDING` and `PENDCHR`, clears `CCPCLR` up to but excluding
`BDOSRME`, then restores the saved bytes and sets the DMA address,
command-buffer maximum and stack guard. It separately clears `BUFOK`
(`90ec6e83:src/boot.asm:61-65`, `90ec6e83:src/boot.asm:422-446`).
Those sweeps are `BA33h–BFFFh` and `BDA5h–BEFFh` respectively. Warm boot also writes retained fields outside
its clearing span, including `LATCHV` and `SVCBSY`
(`b95b2a9:src/boot.asm:130-148`).

### The BIOS's block

The declarations are at `b95b2a9:src/ram.asm:15-136`.

| Addresses | Bytes | Name | Contents | Cleared by |
| --- | ---: | --- | --- | --- |
| `BA33h` | 1 | `CIFF` | Flags a BIOS entry found, its interrupt state | Cold boot |
| `BA34h` | 1 | `CANY` | Nonzero when a data line may be held behind on the logged drive | Cold boot |
| `BA35h` | 1 | `CPEND` | The coalesced pending block: its cache line plus one, 0 for none | Cold boot |
| `BA36h` | 1 | `DSKCUR` | Selected BIOS drive | Cold boot |
| `BA37h–BA3Ch` | 6 | `DSKTRK`, `DSKSEC`, `DSKDMA` | Last track, sector and DMA address set through the BIOS | Cold boot |
| `BA3Dh–BA3Fh` | 3 | `BLKOFF`, `BLKSLOT` | Block within the volume and 128-byte record within that block | Cold boot |
| `BA40h–BA43h` | 4 | `BUFOK`, `BUFDRV`, `BUFBLK` | Validity flag, drive and block of the write-cleared key | Cold boot. Warm boot also clears `BUFOK` |
| `BA44h–BA63h` | 32 | `DRVTAB` | Four drive entries, 8 bytes each | Cold boot |
| `BA64h–BA67h` | 4 | `DRVIDX` | Volume index + 1 for each drive, 0 for none | Cold boot |
| `BA68h–BA6Bh` | 4 | `DRVSLOT` | Vector slot per drive, 0 for none, 1 for 64 bytes or 2 for 256 | Cold boot |
| `BA6Ch–BAABh` | 64 | `DPHTAB` | Four 16-byte DPHs | Cold boot |
| `BAACh–BAADh` | 2 | `LOGINV` | BDOS logged-in drive vector | Cold boot |
| `BAAEh–BB2Dh` | 128 | `DIRBUF` | Shared directory buffer | Cold boot |
| `BB2Eh–BB2Fh` | 2 | `CSVDUM` | Unused check-vector placeholder | Cold boot |
| `BB30h–BB31h` | 2 | `STUBAD` | BDOS entry jump address | Cold boot |
| `BB32h–BB90h` | 95 | `PIBLK` to `PIROWT` | PICO console table, width, registry record, pages, registers and row addresses | Cold boot |
| `BB91h` | 1 | `MNTCNT` | Mount/volume-service scratch count | Cold boot |
| `BB92h–BBB1h` | 32 | `MNBUF` | Container header or descriptor copied from a cache line | Cold boot |
| `BBB2h–BC01h` | 80 | `LINEBUF` | Display-row scratch for terminal moves and LCD drive rows | Cold boot |
| `BC02h–BC0Fh` | 14 | `VPUTV` to `VFNV` | Seven display-table vectors | Cold boot |
| `BC10h–BC13h` | 4 | `VSTOP` to `CONMOD` | Scroll-region limits, PICO claim and applied console mode | Cold boot |
| `BC14h–BC16h` | 3 | `LCDEN`, `LCDCT`, `LCDSH` | The character LCD's entry mode, display control and shift as last set, for `TN_LSAV` | Cold boot |
| `BC17h–BC18h` | 2 | `SVCRC`, `SVCRA` | Service-loader failure code and INIT's A | Cold boot |
| `BC19h–BC48h` | 48 | `BSTKB` | BIOS stack up to exclusive top `BSTK` | Cold boot |

The write-cleared key identifies a block cleared for a new allocation rather
than read from the card. Clearing `BUFOK` prevents reuse of the old key.
A new type-2 write can still clear its block without a pre-read
(`b95b2a9:src/bios.asm:298-358`).

### The CCP's block

The declarations are at `b95b2a9:src/ram.asm:141-208`. `CCPCLR` is
`BDA5h`. The FCBs and command buffer below it survive
the warm clearing sweep for another chained piece.

| Addresses | Bytes | Name | Contents | Cleared by |
| --- | ---: | --- | --- | --- |
| `BC49h–BC6Ch` | 36 | `CMDFCB` | Command FCB | Cold boot |
| `BC6Dh–BC90h` | 36 | `RENFCB` | Second FCB for `REN` and `COPY` | Cold boot |
| `BC91h` | 1 | `CMDBUF` | Function 10 maximum, 127 | Cold boot. Warm boot writes 127 |
| `BC92h` | 1 | `CMDLEN` | Command-line length | Cold boot |
| `BC93h–BD12h` | 128 | `CMDTXT` | Retained command line | Cold boot |
| `BD13h–BD14h` | 2 | `APIRTPC` | Reserved outer hardware/BIOS return context | Cold boot |
| `BD15h–BD40h` | 44 | `RLBL` | The prompt's volume labels, 11 bytes for each of A: to D: | Cold boot |
| `BD41h–BD42h` | 2 | `PgLine`, `PgCol` | The pager's row and column | Cold boot |
| `BD43h–BD44h` | 2 | `HistHead`, `HistPos` | The history's next store and the end of the line shown | Cold boot |
| `BD45h–BDA4h` | 96 | `HistRing` | The command history, zero-ended lines | Cold boot |
| `BDA5h` | 1 | `BOOTDRV` | Drive selected for CCP entry | Cold and warm boot |
| `BDA6h–BDB1h` | 12 | `CMDSTRT` to `ERAALL` | Parser pointers and DIR and ERA state | Cold and warm boot |
| `BDB2h–BE31h` | 128 | `LOADBUF` | CCP scratch record | Cold and warm boot |
| `BE32h–BE3Ch` | 11 | `STKGUARD` | CCP stack guard, `A5h` in each byte | Cold and warm boot. Warm boot then writes `A5h` |
| `BE3Dh–BE6Ch` | 48 | `CSTKBAS` | CCP stack up to exclusive top `CSTKTOP` | Cold and warm boot |

A retained command line can be cancelled before it runs. With no shell,
the CCP runs a function 47 line as a whole. A failed warm pass retains
acknowledged data but writes 2 to CHPOS, cancelling continuation
(`0701241:src/cache.asm:638-649`).
[Chapter 22](22-chains-across-warm-boot.md) explains the other cancellation
paths.

### The BDOS's block

The declarations are at `90ec6e83:src/ram.asm:252-266` for the buffered key
and `b95b2a9:src/ram.asm:215-294` for the original layout. Warm boot clears
the block, restores the two saved bytes and sets the DMA address to `0080h`.

| Addresses | Bytes | Name | Contents | Cleared by |
| --- | ---: | --- | --- | --- |
| `BE6Dh–BE71h` | 5 | `OLDSP`, `ERRMODE`, `PARAM` | Caller SP, function 45 error mode and caller DE | Cold and warm boot |
| `BE72h–BE73h` | 2 | `COLUMN`, `LISTEN` | Console column and `^P` list-copy flag | Cold and warm boot |
| `BE74h–BE75h` | 2 | `PENDING`, `PENDCHR` | Pending-character flag and the byte already read by BDOS | Cold boot |
| `BE76h–BE7Ah` | 5 | `LINPTR` to `HFLAG` | Line-input pointer and counts, and `HFLAG`, set for a prompt's history line | Cold and warm boot |
| `BE7Bh–BE80h` | 6 | `CURDRV` to `DEFALV` | Bound/default drive and default DPB/vector pointers | Cold and warm boot |
| `BE81h` | 1 | `USERNO` | User number | Cold and warm boot |
| `BE82h` | 1 | `WRFLAG` | CCP-set flag for its disk reset | Cold and warm boot |
| `BE83h–BE84h` | 2 | `WARMV` | Drives whose allocation vectors need rebuilding to their mark | Cold and warm boot |
| `BE85h–BE86h` | 2 | `ROVEC` | Read-only drive vector | Cold and warm boot |
| `BE87h–BE88h` | 2 | `CURDMA` | DMA address | Cold and warm boot. Warm boot then writes `0080h` |
| `BE89h–BE92h` | 10 | `DPHPTR` to `XLTPTR` | Bound DPH, DPB, directory buffer, allocation vector and translation-table pointers | Cold and warm boot |
| `BE93h–BEBFh` | 45 | `CURTRK` to `DIRSEC` | Directory search, allocation scan and file-position state | Cold and warm boot |
| `BEC0h–BEFFh` | 64 | `STKBASE` | BDOS stack up to exclusive top `STKTOP` | Cold and warm boot |

### Above the RAM BIOS table

The declarations are at `b95b2a9:src/ram.asm:301-475`. These
addresses lie above the warm clearing span. Cold-only clearing therefore
describes storage lifetime, not an assurance that its value remains unchanged.
The history is in the CCP's block and the rest of the startup file is the
shell's, so no field here holds them. `CPEND`, in the BIOS's block, holds the single pending-block boundary outside the logged drive, as in
[Chapter 19](19-cache-and-persistence.md)
(`b95b2a9:src/ram.asm:309-325`, `b95b2a9:src/ram.asm:405-410`,
`b95b2a9:docs/memory-map.md:60-81`).

| Addresses | Bytes | Name | Contents | Cleared by |
| --- | ---: | --- | --- | --- |
| `BF33h–BF3Dh` | 11 | `SDBYTE` to `SDXB` | SD addressing flag, big-endian argument, little-endian block address, last error and cache-transfer bank selector | Cold boot |
| `BF3Eh–BF3Fh` | 2 | `CNEXT`, `CWTYPE` | Replacement index and BIOS write type | Cold boot |
| `BF40h–BF42h` | 3 | `SvcJump` | `TEC_SVC`, the `JP` to the numbered services | Cold boot. Cold and warm boot write it |
| `BF43h–BF49h` | 7 | `KBMASK` to `KBTP` | Matrix scan state and the pending arrow or function-key tail: its length and its address in ROM | Cold boot |
| `BF4Ah–BF4Dh` | 4 | `PIVEC`, `GLVEC` | Console-table pointers, `PIBLK` for PICO or 0 when absent, and GLCD's table | Cold boot |
| `BF4Eh–BF51h` | 4 | `XMDST` to `MVREST` | MVCOPY source/destination banks and remaining byte count | Cold boot |
| `BF52h–BF53h` | 2 | `PZTOP` | Committed top restored to `0006h` by warm boot | Cold boot |
| `BF54h–BF55h` | 2 | `PRGCODE` | Function 108 program return code | Cold boot |
| `BF56h–BF5Ah` | 5 | `LOADTOP` to `SLDL` | Exclusive loaded-record end, last service-loader record and relocation delta | Cold boot |
| `BF5Bh–BF61h` | 7 | `SVCBSY` to `SHOWN` | Loader busy flag, registry head, lowest service page, generation and the shell's table `SHOWN` | Cold boot |
| `BF62h–BF63h` | 2 | `CVSLOT` | The armed COM launch, published as `COMVEC` | Cold boot |
| `BF64h` | 1 | `STFLAG` | `FFh` during a startup line, 0 during a typed line | Cold boot |
| `BF65h` | 1 | `STPOS` | Startup state: 0 untried, 1 a record waits, `80h` done | Cold boot |
| `BF66h` | 1 | `CHPOS` | Bit 0 a function 47 line in `CMDTXT`, bit 1 the rest of the line dropped | Cold boot |
| `BF67h–BF84h` | 30 | `HKQ` | First-dirty line queue | Cold boot |
| `BF85h–BFA2h` | 30 | `HKROUND` | Frozen eligibility round | Cold boot |
| `BFA3h` | 1 | `HKCNT` | Dirty queue count | Cold boot |
| `BFA4h` | 1 | `HKRPOS` | Next round position | Cold boot; abandoned round reset at warm boot |
| `BFA5h` | 1 | `HKRLEN` | Frozen round length | Cold boot; abandoned round reset at warm boot |
| `BFA6h` | 1 | `HKDEP` | Logical outer/nested depth | Cold boot; abandoned context reset at warm boot |
| `BFA7h` | 1 | `HKBUSY` | Worker/report guard | Cold boot; abandoned context reset at warm boot |
| `BFA8h` | 1 | `HKERR` | Deferred/reported write episode | Cold boot |
| `BFA9h–BFAAh` | 2 | `HKSP` | Saved caller SP and brief wrapper scratch | Cold boot |
| `BFABh–BFACh` | 2 | `HKGRD` | Worker stack guard | Cold boot |
| `BFADh–BFE4h` | 56 | `HKSTKB` | Worker stack, exclusive top BFE5h | Cold boot |
| `BFE5h` | 1 | `RXFULL` | Nonzero while a console byte is pending in `RXCHAR` | Cold boot |
| `BFE6h` | 1 | `RXCHAR` | Pending console byte | Cold boot |
| `BFE7h` | 1 | `CONDEV` | Device/switch status and LCD recovery-word ownership bits | Cold boot |
| `BFE8h` | 1 | `VROW` | Terminal cursor row | Cold boot |
| `BFE9h` | 1 | `VCOL` | Terminal cursor column | Cold boot |
| `BFEAh` | 1 | `VWID` | Video-console columns, 0 for serial | Cold boot |
| `BFEBh` | 1 | `VHGT` | Video-console rows | Cold boot |
| `BFECh` | 1 | `ESCST` | Escape-parser state | Cold boot |
| `BFEDh` | 1 | `ESCP1` | First numeric escape parameter | Cold boot |
| `BFEEh` | 1 | `ESCP2` | Second numeric escape parameter | Cold boot |
| `BFEFh` | 1 | `KBLAST` | Last held matrix key, `FFh` for none. `abi.inc` publishes it for a service that scans the matrix, and the workspace label is `KBSLOT` (`b95b2a9:src/abi.inc:311-318`) | Cold boot |
| `BFF0h` | 1 | `VATTR` | `80h` for reverse video | Cold boot |
| `BFF1h` | 1 | `VCURV` | 1 while the cursor cell is drawn reversed | Cold boot |
| `BFF2h–BFFFh` | 14 | `MNTBLK` to `MNTLN` | Remaining mount/volume-service scratch | Cold boot |

`CIFF` occupies one byte; `CANY` uses the byte after it. The CCP sets `HFLAG` to `FFh` for the function 10 call that reads
a prompt's line, its own or the one inside the shell's `LINE` entry, so that call can use the history. `SHOWN` holds
the address of the shell's entry table, 0 with no shell. `CONDEV` combines switch, probe
and ownership state so its bits do not all prove device presence
(`b95b2a9:src/ram.asm:235`, `b95b2a9:src/ram.asm:388`, `b95b2a9:src/ram.asm:321-329`,
`b95b2a9:src/cpm/ccp.asm:297-326`,
`b95b2a9:src/layout.asm:71-76`, `b95b2a9:src/cpm/ccp.asm:202-204`). `SVCRA`
identifies a cause only when `SVCRC` is 1. Record-validation failure after
successful INIT sets it to 0 (`b95b2a9:src/loader.asm:426-444`).
[Chapter 25](25-loading-and-removing-services.md) explains those load outcomes.

The housekeeping rows above use 0701241's internal layout. The 126 bytes
were already reserved: 68 queue/round/context, guard 2 and worker 56. APIRTPC
remains the separate existing BD13h–BD14h return slot. RXFULL and later console
addresses do not move. Warm entry resets round position/length and abandoned
API context, not HKQ/HKCNT or acknowledged data
(`0701241:src/ram.asm:412-439`, `0701241:src/boot.asm:135-139`).

## EXPAND 1

These fixed bank addresses hold the cache (`b95b2a9:src/layout.asm:32-42`,
`b95b2a9:docs/memory-map.md:83-96`):

| Addresses | Bytes | Contents |
| --- | ---: | --- |
| `8000h–BBFFh` | 15,360 | 30 cache lines of 512 bytes |
| `BC00h–BC77h` | 120 | `CTAB`, four-byte card-block key per line, `FFFFFFFFh` when empty |
| `BC78h–BC7Fh` | 8 | Unused |
| `BC80h–BC9Dh` | 30 | `CDIRTY`, one dirty byte per line |
| `BC9Eh–BCFFh` | 98 | Unused |
| `BD00h–BFFFh` | 768 | Unused. The host model watches it so that a stray write fails |

The command history is in the CCP's block of the resident workspace, not in this bank
(`b95b2a9:docs/shell.md:23-31`).

Cold boot clears the whole bank and then marks every cache key empty
(`b95b2a9:src/boot.asm:239-256`). No BDOS or BIOS interface allocates a
program range there. Direct latch access can expose the bank but the
resident EXPAND 0 stacks disappear while it is selected. Cache
routines exclude maskable interrupts and restore the latch before any stack
operation (`b95b2a9:src/bios.asm:379-449`, `b95b2a9:src/sd.asm:469-574`,
`b95b2a9:src/sd.asm:586-655`).

A jump to `0000h` with EXPAND 1 still selected reaches `BF03h` in that bank.
With its normally cleared unused bytes, execution continues through zeros
into the ROM at `C000h`. `RSTENT` distinguishes that entry from reset and
warm boot selects EXPAND 0 before setting its stack. Modified bank contents
can break that route. A program using the inherited stack also loses access
to its return word while EXPAND 1 is visible
(`b95b2a9:src/boot.asm:22-40`, `b95b2a9:src/boot.asm:130-140`,
`b95b2a9:src/boot.asm:304-309`, `b95b2a9:src/cpm/ccp.asm:510-520`).
[Chapter 16](16-reset-and-boot.md) explains the exit paths and their limits.

## The stacks

The stack reservations are defined by `BOOTSTK`, `BIOSSTN`, `CCPSTN` and
`BDOSSTN`
(`b95b2a9:src/layout.asm:95`, `b95b2a9:src/layout.asm:110-112`).

| Stack | Addresses | Bytes | Use |
| --- | --- | ---: | --- |
| Boot | Below `8000h` | | Cold boot until workspace clearing finishes |
| BIOS | `BC19h–BC48h` | 48 | Warm boot |
| CCP | `BE3Dh–BE6Ch` | 48 | CCP and a program's inherited stack, with `0000h` pushed at launch |
| BDOS | `BEC0h–BEFFh` | 64 | BDOS functions and their BIOS calls, plus cold boot after workspace clearing |
| Housekeeping | `BFADh–BFE4h` | 56 | Private write/notice worker, guard BFABh–BFACh |

Cold boot switches from `BOOTSTK` to `STKTOP` after clearing the workspace.
Console initialisation, banner, mount, drive listing and the diagnostic prompt
use that BDOS stack before the CCP starts. Diagnostic retries set `STKTOP`
again (`b95b2a9:src/boot.asm:35-68`, `b95b2a9:src/boot.asm:79-113`).
A BDOS call saves caller SP in `OLDSP`, sets SP to `STKTOP` and restores
caller SP on return (`b95b2a9:src/cpm/bdos.asm:124-129`,
`b95b2a9:src/cpm/bdos.asm:211-216`).

Services run on their caller's stack. `SVCLIM` limits the combined additional
use to 8 bytes on BDOS, 12 on BIOS and 6 on CCP
(`b95b2a9:src/tables.asm:141-146`, `b95b2a9:src/loader.asm:225-254`). The
historical recovery host-model census measures bases of 30, 18 and 26 bytes
respectively. Adding
the declared limits and a two-byte NMI return-frame reserve gives 40/64,
32/48 and 34/48 bytes. No arbitrary handler body is reserved. The BDOS's census, its
deepest use of all, is 32 bytes (`57a8c38:docs/services.md:309-333`). The
shell runs its `LINE` entry on its own 48-byte stack and declares none of
the BDOS's, BIOS's or CCP's stacks (`b95b2a9:docs/services.md:347-354`).
[Chapter 15](15-state-and-memory.md#five-stacks-for-different-stages)
explains their scope and [Chapter 25](25-loading-and-removing-services.md)
explains declaration checks.

## Reproducing the figures

`npm run media` writes the summary into `docs/memory-map.md` from
`build/tecos/census.json` and the build's symbol file
(`b95b2a9:tools/media.mjs:68-104`, `b95b2a9:tools/media.mjs:197-212`,
`b95b2a9:tools/media.mjs:301-302`). Chapter 27 describes ROM/media construction.
The lookup below reads `build/tecos/tecos.d8.json` after `npm run build`:

```sh
node -e '
const s = JSON.parse(require("fs").readFileSync("build/tecos/tecos.d8.json", "utf8")).symbols;
for (const n of process.argv.slice(1)) {
  const x = s.find((y) => y.name === n);
  console.log(n, (x.address ?? x.value).toString(16).toUpperCase() + "h");
}' CMDTXT PRGCODE CHPOS
```

It prints:

<!-- Tecos faabc28, ROM 35345e46: host-tool output of the lookup above. -->
```text
CMDTXT BC93h
PRGCODE BF54h
CHPOS BF66h
```

A symbol lookup describes the artifact whose symbols it reads. Use that
build's symbol file and identity when inspecting a later map.
Page zero, the cache addresses, RAM BIOS origin `BF00h` and ROM table
origin `C003h` are fixed by the inspected contract. Other addresses can move
with a source change (`b95b2a9:src/layout.asm:30-69`, `b95b2a9:src/abi.inc:307-309`,
`b95b2a9:src/layout.asm:99-100`, `b95b2a9:tools/build.mjs:237-248`).
