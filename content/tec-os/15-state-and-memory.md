---
title: State and memory inside Tecos
parent: Tecos
nav_order: 15
nav_group: "Inside Tecos"
---

# 15. State and memory inside Tecos

<!-- Checked against Tecos faabc28 and its starter card on 5 December 2026; captures are rerun with scripts/recapture.py. -->

An ordinary program exit preserves services and command history but resets the
BDOS state for the next program. These different lifetimes follow RAM
boundaries: boot clears some regions, retains others and reconstructs selected
values. Following those boundaries explains how a new program starts without
dismantling its resident environment.

ROM holds the CCP's command processing, BDOS file and console operations and
BIOS device routines. RAM holds their changing state. EXPAND 1 stores cache
buffers outside the TPA.
SHELL.SVC reserves eight
pages from the TPA. The prompt's 96-byte history ring is in the CCP's
workspace, below the span warm boot clears.

## Two banks at the same addresses

The Z80 sees 64 KiB of addresses. Fixed RAM covers `0000h–7FFFh` and ROM
covers `C000h–FFFFh`. The intervening `8000h–BFFFh` window selects a 16 KiB
half of U9 RAM, EXPAND 0 or EXPAND 1. Switching changes the storage visible at
those addresses.

During ordinary program execution EXPAND 0 supplies upper program memory,
workspace and stacks. Selecting EXPAND 1 replaces them with cache storage.
Thus `BF00h` addresses the RAM BIOS table only in EXPAND 0. Fixed RAM and ROM
remain accessible in either view.

System-latch bit 2 at port `FFh` selects EXPAND 1 when set. Bit 0 removes the
boot overlay when set. After reset the overlay maps the first 2 KiB of ROM at
`0000h–07FFh`. Cold boot writes LATCLAS, `01h`, to remove it and select EXPAND
0.

Temporary switches must preserve the other latch bits. Tecos records the
write-only port's normal value in LATCHV at `0040h` in fixed RAM. A switch
reads that byte, sets bit 2 for the port write and restores the saved value
afterwards. Cache lookup uses this sequence. Caps Lock's bit 7 survives it and
keyboard toggling updates both LATCHV and the port.

CP/M assigns `0040h–004Fh` to BIOS scratch. Tecos uses only `0040h` and
leaves the remaining fifteen bytes zero after cold boot. Console state is
in the workspace. MVCOPY can reach buffers below `8000h` directly while
the cache bank is selected because fixed RAM stays visible.

![Fixed RAM and ROM remain visible in both bank views. Selecting EXPAND 1 hides upper program RAM and its stacks.](/images/tec-os/bank-window.svg)

## The workspace across a program exit

Each build fixes the workspace layout. BIOS, CCP and BDOS blocks lie below the
`BF00h` RAM BIOS table and each ends in a stack. SD state, cache controls and
other retained bytes lie above it. ram.asm reserves this storage with DS. Boot
code supplies initial values rather than copying workspace bytes out of ROM.

Cold boot clears WSBASE through WSEND. Warm boot clears only CCPCLR through
the BDOS block's end. The CCP FCBs and command buffer lie below CCPCLR while
parser scratch, CCP stack and all BDOS state lie inside the cleared span. This
placement preserves unexecuted command text across exit while resetting the
next program's BDOS environment.

Warm boot treats the storage regions as follows:

| Storage | Warm-boot treatment |
| --- | --- |
| BIOS disk and display state | Outside the clearing sweep, with selected fields restored separately |
| CCP FCBs and command text | Outside the sweep |
| CCP working state and BDOS block | Cleared by `CPMINIT` |
| RAM BIOS jump table | Left in place |
| State above that table | Outside the sweep, with selected fields updated separately |
| EXPAND 1 | Outside the sweep, with dirty cache lines flushed |

Being outside the sweep does not make every value immutable. Warm boot
restores EXPAND 0 and LATCHV, releases PICO claims and clears the loader busy
flag. It restores display mode and full-screen scrolling. CPMINIT reinstates
DMA at `0080h`, command maximum 127 and the `A5h` stack guard.

CPMINIT also clears BUFOK, invalidating the key that permits continued writes
without a pre-read. Newly allocated blocks may still qualify for a clear
without reading. Warm boot attempts a bounded queued-data pass. Failed
acknowledged lines remain available, while CWBOOT cancels the current command
remainder through CHPOS. Separate notices report pending or recovered cache
state.

The retained BIOS block includes drive assignments and the logged-in vector.
Above the BIOS table sit the registry, return code and startup position.
Console storage also retains PICO width. Warm boot can reuse these while
reconstructing the next environment. Cold boot clears them after reset,
although recognised volume assignments may be reconstructed.

Cold boot copies seventeen three-byte BIOS jumps to `BF00h`. Warm boot
preserves that copy and therefore preserves replacement entries. Allocation
vectors are filled when their drives log in. Separately PZINIT rewrites the
three-byte BDOS entry at every warm boot.

The build positions WSBASE so the lower workspace ends at `BF00h`. Retained
storage resumes after the 51-byte table at `BF33h` and continues to WSEND.
Build checks keep those reservations below ROM but do not constrain every
store a program might make. [Appendix
C](appendix-c-memory-map.md#the-resident-workspace) lists internal variables
and addresses. Applications obtain dimensions through INFO, which returns VWID
in L and VHGT in H, instead of reading private variables.

## Allocation vectors below the workspace

Below the fixed workspace, allocation vectors vary with the card. A vector
marks each used allocation block with a set bit. Login constructs it from the
directory and later allocation scans RAM. Its size is `DSM / 8 + 1` bytes
where DSM is the last block number. G1M's 511 requires 64 bytes and G8M's 2047
requires 256.

A drive's 16-byte disk parameter header, DPH, includes the vector pointer set
by ALVINIT after mount. ALVINIT subtracts slot sizes from WSBASE in drive
order. Format 1.1 may specify a nonzero drive count. That reserves slots from
A for the stated count, including unmounted drives: 256 bytes each when the
card holds a G8M volume, otherwise 64. Each slot then fits any volume on the
card.

Without a drives field, as on format 1.0 cards, only mounted drives receive
slots sized to their DSM. DRVSLOT records 0 for absent, 1 for 64 bytes and 2
for 256. Later mounts must fit the cold-boot slot. G1M on A and G8M on B need
320 bytes. The starter card holds only G2M volumes and asks for four drives,
so it reserves four 64-byte slots, 256 bytes, and any of its volumes fits any
drive.

ALVINIT subtracts another three bytes below the lowest vector for the BDOS
stub. STUBAD records its address and PZINIT writes JP BENTRY there. With no
services the stub address is PZTOP and the word at `0006h`. A resident service
allocates whole pages below it. Its relocated header begins with another JP
BENTRY and lowers `0006h` to its base page.

On the starter card workspace begins at `BA33h`. Four 64-byte vectors occupy
`B933h–BA32h` and the stub occupies `B930h–B932h`. This leaves 47,152 TPA
bytes at `0100h–B92Fh`. A two-volume G1M/G8M card without a drives field needs
320 vector bytes. Its stub at `B8F0h` leaves 47,088 bytes. Startup's
eight-page SHELL.SVC lowers the starter boundary to `B100h`, or 45,056
bytes. [Appendix C](appendix-c-memory-map.md#the-cpu-s-address-space) records
these layouts. The workspace below `BF00h` is 1,229 bytes and warm boot clears
347 at `BDA5h–BEFFh`. Above the table 205 bytes occupy `BF33h–BFFFh`.
The offered build also enforces the older
minimum starter TPA of 45,830 bytes.

## Page zero is rebuilt selectively

Page zero supplies entry points at fixed addresses. After cold boot clears all
256 bytes, PZINIT writes JP BF03h at `0000h` and the PZTOP jump at `0005h`.
Warm boot repeats them and rewrites the stub while retaining IOBYTE at `0003h`
and the drive at `0004h`.

Restart slots have a separate lifetime rule. A sweep gives RST 1–6, `0008h`
to `0037h`, seven zero bytes and RET whatever they hold. At `0038h` it retains
a JP only above PZTOP, in resident memory or ROM, and otherwise writes EI,
RETI and zeros. Cold boot's interrupt mode 1 routes maskable interrupts to that
address.

Before launching a program the CCP fills the `005Ch` FCB and `0080h` tail,
which later doubles as default DMA. The CCP also writes load drive at `0050h`.
PZINIT does not fill that byte. It copies the command FCB's drive code, 0 for
current and 1 for A, so fallback loading from A gives 1. [Appendix
C](appendix-c-memory-map.md#page-zero) lists the fields.

<a id="four-stacks-for-different-stages"></a>

## Five stacks for different stages

Cold boot needs a stack before testing banked RAM. It sets SP to BOOTSTK at
`8000h`, with pushes going into fixed RAM below. Only after the check and
workspace clear does it select the BDOS stack at STKTOP. COLDRT resets that
stack for every diagnostic retry. Initial console setup, banner, mount, drive
listing and diagnostics use it before CCP entry.

Warm boot must clear the CCP and BDOS stacks without using either. It selects
EXPAND 0 first and sets SP to BSTK, the 48-byte BIOS stack's top. Later the
CCP uses its own 48-byte CSTKBAS–CSTKTOP stack. Launch pushes the warm-boot
word before jumping to `0100h`, leaving 46 bytes for program calls and saves.

BDOS entry saves the caller's SP in OLDSP and selects its 64-byte
STKBASE–STKTOP stack. Function work and its BIOS calls use that stack. The
result path reinstates SP so the caller's return word stays on its own stack
throughout.

An eleven-byte guard lies below the CCP's 48-byte stack, together occupying 59
bytes. Warm boot fills the guard with `A5h`. Another value proves an overwrite
but does not identify its source instruction. CP/M's eight call levels plus
inherited return word use 18 bytes.

The historical recovery host-model census records no-resident bases of 18 bytes for BIOS and 26
for CCP, including bare-ROM CD selection and refusal. BDOS's maximum over the
census is 32. Its no-resident base is 30 across serial and PICO paths,
diagnostics, recognised reset and A's pending-block flush points. Service
limits add 8 BDOS bytes, 12 BIOS bytes and 6 CCP bytes to their bases. With a
two-byte NMI return-frame reserve the totals are 40 of 64, 32 of 48 and 34 of
48 respectively, leaving at least a quarter free. These reservations do not
cover an arbitrary interrupt handler or an interrupt-initiated OS call.
SHELL's LINE switches immediately to its

private 48-byte stack. Its header declares no BDOS, BIOS or CCP stack bytes.
Housekeeping temporarily uses a fifth physical stack: 56 bytes at
BFADh–BFE4h, guarded by BFABh–BFACh. Writes and notices run there before
restoring the caller's SP. The logical caller's BDOS restrictions remain;
console callbacks must return normally. The independent refusal account is
28 base bytes plus hook allowance 12 and a two-byte synthetic NMI frame,
42 of 56. That scope covers no arbitrary handler or unsafe-bank NMI.

Queue/round/context 68, guard 2 and worker 56 consume the existing reserved
126 bytes. They add no fixed allocation or shell page. The +36-byte recovery
allocation, public 48/64/48 stacks and the shell's page count remain unchanged.

[Appendix C](appendix-c-memory-map.md#the-stacks) lists reservations and
addresses.

The offered source retains these reservations and limits. SVCLIM bounds
combined declarations because every service adds depth to its caller's stack.
The test watches memory writes but excludes LDIR from depth calculation.
Workloads cover consoles, write-behind, diagnostics, chains and deep CCP
paths. Assertions require an intact guard and at least a quarter free after
measured use. They also require that margin after combining each base,
service allowance and two-byte NMI reserve. Source inspection establishes what
is checked rather than a new passing run.

The stack test triggers keypad NMI only at a new depth with RETN installed at
`0066h`. Reported depths exclude the NMI frame since Tecos supplies no
handler there. Normally that address is inside the default FCB at `005Ch`.
Keeping the keypad NMI jumper disabled prevents entry into its bytes during
ordinary use.

## EXPAND 1 and the stack boundary

The cache bank holds 30 lines of 512 bytes at `8000h–BBFFh`. Four-byte block
keys occupy `BC00h–BC77h` and dirty bytes occupy `BC80h–BC9Dh`. `FFFFFFFFh`
marks an empty key. A nonzero dirty byte means the line is newer than the
card. The final 768 bank bytes at `BD00h–BFFFh` are unused. Source fixes these cache addresses.

Cold boot clears the 16 KiB bank and empties the cache. Warm boot retains its
storage and flushes writes while history survives in the CCP's workspace. No
public BDOS, BIOS or numbered hardware call allocates an EXPAND 1 program
buffer. Direct writes can corrupt a cached block that is later sent to the
card.

The BIOS, CCP and BDOS stacks occupy EXPAND 0's window. Selecting EXPAND 1 hides
them with the workspace and BIOS table. A PUSH writes the other bank and a POP
after switching back reads different storage. Calls, returns and interrupts
use the stack too. Resident routines therefore disable maskable interrupts and
retain temporary values in registers during EXPAND 1 access. A BIOS cache operation
stores entry interrupt flags in CIFF rather than on the hidden stack. It
restores them after switching back.

Cache lookup, RAM detection and SD block loops follow that visibility
constraint. MVCOPY transfers directly between a cache line and fixed RAM with
EXPAND 1 visible. For an EXPAND 0 buffer it switches for every byte's read and
write. Registers retain the temporary byte until the normal bank returns.

A program stack in EXPAND 0 is hidden by the same switch, including its return
word. Page zero remains visible but `0005h` may now point into a cache line.
Normal BDOS calls and balanced returns depend on restoring the program's
ordinary memory view.
