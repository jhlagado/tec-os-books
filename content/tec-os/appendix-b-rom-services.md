---
title: B. The ROM table and hardware services
parent: Tecos
nav_order: 102
nav_group: "Reference"
---

# Appendix B. The ROM table and hardware services

<!-- Checked against Tecos c8683f8, ROM 7a3727a2, ABI 6.4. Unprefixed
     citations are to that revision's files; explicit prefixes retain their
     stated revisions. Console captures use node tools/capture.mjs; the
     historical cost figures name their build. -->

A program can use the board's displays, keyboard and other hardware through
Tecos services as well as the CP/M file and console calls. The ROM table at
`C003h` identifies the interface, and `TEC_SVC`, a jump at `BF40h` in RAM,
reaches 28 numbered services. Numbers 0, 2, 3 and 6 control hardware, 9–11
manage volumes and 12 registers a display driver. Numbers 13–14 read the
registry, 16 sets the shell hook and 17 gives a character's rows. Numbers
18–21 parse a file name, page output, print a drive's prompt and translate a
matrix key, and 22–25 and 27 drive the character LCD. Numbers 1, 4, 5, 7, 8,
15 and 26 are retired. Graphics routines have a separate table in the PICO
record.

Chapter 12 contains complete hardware programs. Chapter 24 explains the
numbered dispatcher and Chapter 14 gives the resident-service and registry
contracts.

Each entry below specifies inputs, results, status and a stack bound for
the caller. A stack bound is an allowance to reserve, not a claim that every
path reaches it.

## The ROM table

The interface is ABI 6.4. Before calling `TEC_SVC`, a program compares the
three bytes at `ABITAB` with `TNA` and `ABIMAJ` with exactly 6. A new major
may renumber services. A new minor adds service numbers at the end, so code
using the 6.0 calls runs on 6.4. A caller of a later addition also checks
`ABIMIN`: the LCD operations need 6.1 and `TN_LSAV` needs 6.3
(`src/abi.inc`, `src/abi.asm`).

| Address | Bytes | Name | Contents |
| --- | ---: | --- | --- |
| `C003h` | 3 | `ABITAB` | The signature, `TNA` |
| `C006h` | 1 | `ABIMAJ` | The major version, 6 |
| `C007h` | 1 | `ABIMIN` | The minor version, 4 |
| `C008h` | 3 | | The retired entry: returns `TN_EBAD` with carry |
| `BF40h` | 3 | `TEC_SVC` | `JP` to the numbered services, in RAM |

Boot writes `TEC_SVC` and points it at the dispatcher. It is not an array of
fixed addresses for individual routines. A resident service may replace its
destination word and forward the numbers it does not handle; boot and the
release of a service's pages restore it (`src/boot.asm:307-338`,
`src/services.asm:29-73`). `ABIEND` is `C00Bh`, and the read-only data block
follows the table.

## Calling a service

C selects the number. B, DE and HL carry the documented arguments. A is never an
input because selection uses it. Except for FIND and LIST, success returns A = 0
with Z set and carry clear. Failure returns a nonzero status with carry set. What a
refusal leaves changed depends on the service. MOUNT/UNMNT, for example, can have
completed some prerequisite writes before refusing. Failed acknowledged data
stays queued and previous physical writes are not undone
(`0701241:docs/recovery.md:58-84`), as their section explains.

| Status | `abi.inc` | Meaning |
| ---: | --- | --- |
| 0 | | Success |
| 1 | `TN_EBAD` | No such number, a retired number, an out-of-range argument or a rejected request |
| 2 | `TN_ENODV` | The device isn't fitted or isn't the console |

Hardware failures and an invalid service number set NZ as well as carry. Volume
and driver failures leave Z undefined so their callers test carry or A.
FIND/LIST use carry and return a generation in A on success.

SVTAB holds one word per number. The dispatcher enters that routine with B, DE
and HL restored and the caller's return address next on the stack. A number from
`TN_COUNT`, 28, upwards returns status 1 with B, DE and HL unchanged
(`src/services.asm:48-113`, `src/tables.asm:113-170`). Outer entry attempts
queued work first and owns the existing return slot through `APIRTPC` and
`HKAPIRET`; nested calls inherit it. GLYPH, PARSE and ASCII skip that step
(`src/services.asm:29-47`, `0701241:src/hk.asm:238-274`).

Each numbered service handler uses the caller's stack; the outer housekeeping
worker temporarily uses its own. Calls preserve their incoming interrupt state.
IX, IY and the alternate registers are preserved except that MOUNT, UNMNT and
DESC may change IX and the alternates. Treat registers not documented as
results as destroyed (`src/abi.inc`).

| `C` | Name | `abi.inc` | Takes | Stack bound |
| ---: | --- | --- | --- | ---: |
| 0 | `INFO` | `TN_INFO` | nothing | 6 |
| 1 | | | retired: `DigScan` in `DIGTONE.INC` | |
| 2 | `LCD` | `TN_LCD` | `B` = row, `HL` → 20 characters | 10 |
| 3 | `VIDEO` | `TN_VIDEO` | `B` = 1 claim, 0 release | 12 |
| 4 | | | retired: `PlayTone` in `DIGTONE.INC` | |
| 5 | | | retired: a program reads the joystick | |
| 6 | `KEYS` | `TN_KEYS` | `HL` → 8 bytes | 4 |
| 7 | | | retired: the console's `ESC [ r ; c H` | |
| 8 | | | retired: `RtcClock` in `RTC.INC` | |
| 9 | `MOUNT` | `TN_MOUNT` | `B` = drive, `E` = container index | 24 |
| 10 | `UNMNT` | `TN_UNMNT` | `B` = drive | 24 |
| 11 | `DESC` | `TN_DESC` | `E` = container index, `HL` → 32 bytes | 24 |
| 12 | `DRVR` | `TN_DRVR` | `B` = 3 `UC1:`, `HL` = a driver's table | 4 |
| 13 | `FIND` | `TN_FIND` | `DE` → a record's name, `B` = the least version | 8 |
| 14 | `LIST` | `TN_LIST` | `B` = an index | 8 |
| 15 | `FONT` | `TN_FONT` | retired: returns status 1 | 4 |
| 16 | `SHELL` | `TN_SHELL` | `HL` = a shell's table or 0 | 4 |
| 17 | `GLYPH` | `TN_GLYPH` | `B` = character, `HL` → 8 bytes | 4 |
| 18 | `PARSE` | `TN_PARSE` | `HL` → a name, `DE` → a 36-byte FCB | 10 |
| 19 | `PAGE` | `TN_PAGE` | `E` = a byte to print | |
| 20 | `PRMPT` | `TN_PRMPT` | `E` = a drive | |
| 21 | `ASCII` | `TN_ASCII` | `E` = a matrix key, `D` = Shift | 2 |
| 22 | `LCMD` | `TN_LCMD` | `B` = an LCD command | |
| 23 | `LWAIT` | `TN_LWAIT` | nothing | |
| 24 | `LBYTE` | `TN_LBYTE` | `B` = a byte | |
| 25 | `LSTR` | `TN_LSTR` | `HL` → a zero-ended string | |
| 26 | | | retired: `FILEREC.INC` | |
| 27 | `LSAV` | `TN_LSAV` | `B` = 0 save, 1 restore, `HL` → 81 bytes | |

The names and bounds are defined in `src/abi.inc`; a blank bound is one the
file does not state. The build's ABI check verifies the fixed table bytes,
code locations of service entries and INFO's bits. Passing that check does
not prove every routine's contract. Media generation publishes the include as
`dist/abi.inc`.

### Costs and depths

A caller needs room for both its own saved state and the service call.
The stack bounds in the table count bytes below the service's return
address, including dispatcher use. The dispatcher removes its temporary
pushes before entering the routine, so the two depths are not added
together. The caller must also allow for its return word, saved registers
and nested calls.

The historical `57a8c38` cost figures, taken from the JP at the old entry to
the final RET, were: an invalid number 58 T-states, INFO 234, LCD 4,905 and
KEYS 571, with a VIDEO claim 1,210 and releases from 147,212 to 217,348 by
console. They do not price current outer entry maintenance. A CALL adds 17
T-states. No cost is recorded here for the other services.

## The hardware services

Ordinary outer service entry may service queued data and report its state
before a handler checks arguments. The contracts below describe the requested
operation; entry maintenance preserves its functional result.

The hardware calls run without the BDOS. Their implementation in
`src/services.asm` can still change resident state. VCLAIM holds the PICO
claim flag. LCD can clear CONDEV's ROM-word bit and VIDEO release can reset
the selected console's row and column. These fields belong to the resident
workspace, not the transient program.

### 0 INFO

Returns B = device bits, DE = ROM product version, L = console columns and H =
console rows. Serial dimensions are both zero. Status is always 0. Stack bound:
6 bytes. D is the version's major and E its minor so `0001h` means product
version 0.1 rather than ABI 6.4 (`src/services.asm:114-130`).

| Bit | Value | `abi.inc` | Set when |
| ---: | ---: | --- | --- |
| 0 | `01h` | `HWBMTX` | The matrix keyboard is enabled |
| 1 | `02h` | `HWBPICO` | A PICO9918 answered at cold boot |
| 2 | `04h` | `HWBGLCD` | `GLCD.SVC` is in |
| 3 | `08h` | `HWBRTC` | Never: reserved, once the clock's cold-boot probe |
| 4 | `10h` | `HWBCLM` | The PICO9918 is claimed |
| 7 | `80h` | `HWBWRD` | The ROM's word `GLCD?` is on LCD row 3 |

B combines CONDEV with VCLAIM. INFO reads stored state and makes no device
access. A program that needs the clock calls `RtcClock`, which probes it.

### 2 LCD

Takes B = row 0–3 and HL pointing to exactly 20 characters for the 20 × 4 LCD.
Status is 0 on success or 1 for a row above 3, rejected before a write. Stack
bound: 10 bytes (`src/services.asm:131-185`).

Writing row 3 clears HWBWRD. A later GLCD.SVC installation therefore preserves
the program's replacement text instead of blanking it as the ROM's `GLCD?`
message.

### 3 VIDEO

Takes B = 1 to claim the PICO9918 or 0 to release it. Another B returns status 1
before any device test or claim change. For valid modes, status 2 means no
PICO9918 answered at cold boot. Success returns 0. Stack bound: 12 bytes
(`src/services.asm:186-251`).

A claim removes the selected PICO console's cursor and stores HWBCLM in VCLAIM.
While claimed, PICO console output is discarded and its cursor and page-flip
paths do not draw on the chip. The program can use its registers and video
memory (VRAM) through the graphics entries or ports.

Release with no claim returns status 0 without restoring anything. Otherwise it
clears VCLAIM and calls the ROM PICO console's restore routine when that console
started at cold boot. Mode, font and displayed page are restored. If PICO is
selected, release also clears its screen and homes its cursor. With the
Matrix switch disabled the ROM console did not start so release leaves the chip's
programmed state alone. Warm boot first writes 80h to its register 1, blanking it,
and releases an active claim before rebuilding page zero
(`b95b2a9:src/pico.asm:326-362`, `b95b2a9:src/boot.asm:130-156`).

### 6 KEYS

Takes HL pointing to eight bytes and stores matrix rows 0–7, with a 1 for each
pressed switch. Status is always 0. Stack bound: 4 bytes (`src/services.asm:252-277`).

Each input reads port `FEh` with one low bit in the high address byte, from
`FEh` for row 0 to `7Fh` for row 7. KEYS does not test keyboard presence. INFO's
HWBMTX bit reports whether the matrix keyboard is enabled.

### The retired hardware numbers

Numbers 1, 4, 5, 7 and 8 were the digits, the speaker, the joystick,
positioned text and the clock. ABI 6.2 retired them, and each returns
`TN_EBAD` with carry. The digits, speaker and clock are now routines a program
assembles in from the include files on the card's ASM volume; the joystick is
one port read, and positioned text is the console's
(`src/abi.inc`, `docs/rom-services.md`).

`DigScan`, in `DIGTONE.INC`, takes HL pointing to six segment patterns,
leftmost first, scans once and advances HL by six. For each digit it writes
the pattern to port `02h` and selects the digit through port `01h`, from bit
5 for the leftmost to bit 0 for the rightmost. Bit 6 remains high for serial
idle. The lit interval is 3,348 T-states, about 0.84 ms at 4 MHz, including
3,323 T-states for a DJNZ count of 256. It turns the digit off after its
interval and all six are off on return. These figures are counted from the
instructions, not a physical brightness or refresh measurement
(`programs/DIGTONE.INC`).

`PlayTone`, in `DIGTONE.INC`, takes B = delay count and DE = half-cycle count.
It drives port `01h` bit 7 while holding bit 6 high and returns A = 0 with
carry clear. Ordinary toggle spacing is 16 × B + 51 T-states, with B = 0
meaning 256. DE = 0 returns immediately before writing the port. A nonempty
tone ends with the speaker off.

| Instructions | T-states |
| --- | ---: |
| `XOR $80`, `OUT (DGT_PORT),A`, `LD C,B` | 22 |
| `DEC C`, `JR NZ` for `B` rounds, the last not taken | 16 × `B` − 5 |
| `DEC DE`, `LD C,A`, `LD A,D`, `OR E`, `LD A,C` | 22 |
| `JR NZ`, taken | 12 |

The last half cycle is five T-states shorter between its bounding writes. At 4
MHz the ordinary half period gives these calculated frequencies, not
measurements of a physical oscillator:

| `B` | T-states a half cycle | Frequency |
| ---: | ---: | ---: |
| 1 | 67 | 29,851 Hz |
| 10 | 211 | 9,479 Hz |
| 100 | 1,651 | 1,211 Hz |
| 120 | 1,971 | 1,015 Hz |
| 255 | 4,131 | 484 Hz |
| 0 | 4,147 | 482 Hz |

The joystick is read at port `FEh` with BC = `F7FEh`; complementing the byte
gives a 1 for each active line, as the old JOY did. That address also selects
matrix row 3. A pressed switch there can appear as a joystick bit and a
joystick line can appear as a matrix key. The retired diagnostics ROM labelled
the bits after MON-3 as `01h` up, `02h` down, `04h` left, `08h` right, `10h`
fire 2, `20h` pin 9, `40h` fire 1 and `80h` fire 3. Those physical labels
remain unconfirmed (`eee9f64:diag/interact.asm:615-619`).

Positioned text goes through the console: `ESC [ r ; c H` moves the cursor to
row r and column c, counted from 1, and `ESC [ 7 m` and `ESC [ 0 m` turn
reverse video on and off (`docs/console.md`). Chapter 17 lists the sequences.

`RtcClock`, in `RTC.INC`, takes B = 0 to read the DS1302 into seven bytes at HL
or B = 1 to set it from them, and advances HL by seven. Another B returns
status 1 with carry before clock access. Each valid call probes the clock and
returns status 2 with carry if it does not answer, before touching the buffer.
Success returns 0. The seven bytes are BCD seconds, minutes, hours, date,
month, weekday and year. Setting first disables write protection and then
writes `80h` as the final control byte to enable it again. There is no BCD
validation or rollback (`programs/RTC.INC`).

## The volume services

Numbers 9–11 use `src/volsvc.asm`. Drives count from 0 for A. Each returns A = 0
with carry clear or TN_EBAD with carry. Z is undefined on failure. All three have
a 24-byte source stack bound and may change IX and the alternate registers.
Appendix E defines the 32-byte descriptor (`b95b2a9:src/abi.inc:139-169`,
`b95b2a9:src/volsvc.asm:155-198, b95b2a9:src/volsvc.asm:312-322`).

| Condition | Rejected by |
| --- | --- |
| An index past the table or an unreadable descriptor block | MOUNT, DESC |
| A drive past D | MOUNT, UNMNT |
| A volume already on any drive, including the requested drive | MOUNT |
| A missing slot or one too small for the volume | MOUNT |
| An attempt to leave drive A empty | UNMNT |
| A failed cache flush | MOUNT, UNMNT |

A failed flush leaves the drive mapping unchanged. It may already have written
other dirty blocks. Each line whose write failed is kept dirty for the next
flush, so a rejected operation leaves the cache's changes in place
(`b95b2a9:src/volsvc.asm:211-240, b95b2a9:src/volsvc.asm:275-284, b95b2a9:src/volsvc.asm:360-389`, `b95b2a9:src/cache.asm:265-306`).

A format 1.0 card reserves slots only for drives mounted at cold boot. A format
1.1 card reserves a slot for each requested drive, mounted or not, that fits any
volume on the card: 256 bytes when the card has a G8M volume, otherwise 64. A
later mount must fit that reservation (`src/boot.asm:560-612`,
`b95b2a9:src/volsvc.asm:246-265`).

MOUNT and UNMNT flush the card's dirty cache lines before changing a drive. They
reset that drive through BDOS function 37 on the BDOS's own stack so its next
access logs it in from the directory. When MOUNT changes the default drive it
also selects it again through function 14, making functions 27 and 31 report the
new volume immediately. They must be called from outside an active BDOS call.
DESC makes no such BDOS call (`b95b2a9:src/volsvc.asm:211-240, b95b2a9:src/volsvc.asm:275-345`). The
shell's `CD` uses MOUNT and DESC: it walks the card's descriptors with DESC
and mounts by index (`b95b2a9:drivers/shellcd.asm:110-117`, `b95b2a9:drivers/shellcd.asm:166-258`).
The starter recipe supplies no separate `MOUNT.COM` utility
(`b95b2a9:tools/media.mjs:219-250`).

### 9 MOUNT

Takes B = drive 0–3 and E = container index. It mounts that volume in place of
any volume on the selected drive. Status is 0 or TN_EBAD. Stack bound: 24 bytes.
A volume already mounted anywhere is refused, including on the same drive
(`b95b2a9:src/volsvc.asm:211-240`).

### 10 UNMNT

Takes B = drive 1–3 and removes its mount. Drive A cannot be emptied. Status is
0 or TN_EBAD. Stack bound: 24 bytes (`b95b2a9:src/volsvc.asm:275-322`).

### 11 DESC

Takes E = container index and HL pointing to 32 destination bytes. It copies the
descriptor and sets byte 14 to the drive on which the volume is currently
mounted or `FFh` for none. Status is 0 or TN_EBAD. Stack bound: 24 bytes
(`b95b2a9:src/volsvc.asm:182-198, b95b2a9:src/volsvc.asm:415-460`, `b95b2a9:format/format.json:27-38`).

## A display driver's table

### 12 DRVR

Takes B = 3 for UC1: and HL pointing to its driver table. Success returns A = 0,
carry clear and HL = LINEBUF for the row read/write routines. HL = 0 instead
drops UC1:'s table and returns A = 0 with carry clear and HL destroyed. Stack
bound: 4 bytes (`b95b2a9:src/services.asm:530-575`, `b95b2a9:src/video.asm:120-197`).

For an installation, TN_EBAD with carry means B is not 3, a UC1: table is already
installed or the Matrix switch is disabled. TN_ENODV means a STARTUP.CMD line
offered the table while the CON: field was CRT:. A drop with B = 3 is accepted
before those installation checks. B = 1 is always refused because CRT:'s table
belongs to the ROM. Failed calls leave the table unchanged and Z undefined.

The table is eight words. Its first six are routines in this order: put, get,
clear to end of line, restore, read row and write row. The seventh handles page
functions and only CRT: calls it so the GLCD table uses 0. The last word stores
columns then rows as bytes (`b95b2a9:src/video.asm:129-141`, `b95b2a9:drivers/glcd.asm:37-45`).
GLCD.SVC installs from INIT and drops from REMOVE (`b95b2a9:drivers/glcd.asm:60-103`).

Dropping the selected mode's table causes the next console call to choose its
console again. Another selected mode and its screen are preserved
(`b95b2a9:src/video.asm:168-197`).

## The registry

FIND and LIST locate tables published by installed services. Their handlers read
records without themselves calling BDOS or BIOS and use the caller's stack within an
eight-byte bound. Each 13-byte record contains a link word, an eight-byte
name, a version byte and a table address
(`b95b2a9:src/loader.asm:44-46, b95b2a9:src/loader.asm:636-732`).

FIND examines at most 256 records. LIST's byte index selects 0–255. The loader
admits at most 256 records in total and at most 255 from one new service,
validating their locations before linking the chain
(`b95b2a9:src/loader.asm:373-424, b95b2a9:src/loader.asm:482-497`). Both return the eight-bit SVCGEN on success.
Successful removal increments it and can wrap it from 255 to 0
(`b95b2a9:src/loader.asm:97-126, b95b2a9:src/loader.asm:717-720`). Chapter 14 explains pointer lifetime and
generation checks.

### 13 FIND

Takes DE pointing to an eight-byte space-padded name and B = minimum version. It
returns the newest matching record whose version is at least B, with carry
clear, HL = table address and A = generation. Carry set means none. Stack bound:
8 bytes (`b95b2a9:src/loader.asm:636-646, b95b2a9:src/loader.asm:673-732`).

### 14 LIST

Takes B = index from 0, newest first. It returns carry clear, HL = record
address and A = generation or carry set past the end. Stack bound: 8 bytes
(`b95b2a9:src/loader.asm:648-671`).

## The PICO record

When the ROM PICO console starts at cold boot it publishes the permanent
registry tail `PICO`, version 4, in PIBLK. UNLOAD removes resident owners rather
than that tail (`b95b2a9:src/pico.asm:19-68`, `b95b2a9:src/loader.asm:79-126`). In the historical `57a8c38` starter layout, Chapter 14's retained RECS run
found the table at `BBC4h`; on Tecos c8683f8's starter card it is at `BB32h`. That is a layout
coordinate, not a fixed ABI address. Programs obtain the table through FIND. Its
first eight words are the display table described under DRVR, followed by five
entry words:

| Offset | `abi.inc` | Takes | Effect |
| ---: | --- | --- | --- |
| 16 | `PICOREG` | `B` = register, `A` = value | Writes the register |
| 18 | `PICOFIL` | `HL` = VRAM address, `DE` = count, `A` = value | Fills VRAM |
| 20 | `PICOWR` | `HL` = VRAM address, `DE` = source, `BC` = count | Copies RAM to VRAM |
| 22 | `PICORD` | `HL` = VRAM address, `DE` = destination, `BC` = count | Copies VRAM to RAM |
| 24 | `PICOWID` | `A` = 80, 40 or 32 | Sets the console's width to `A` |

The first four entries require the caller to hold VIDEO's claim. They perform no
claim or argument validation and may change AF, BC, DE and HL. Zero count
transfers no data bytes, though the address-setup routine still writes the
control port (`b95b2a9:src/abi.inc:261-274`, `b95b2a9:src/pico.asm:295-429`).

PICOWID was added in record version 3 and is the entry used by CON PICO 40. It
requires an unclaimed chip. Any other width or an active claim returns carry
with no width change. Success changes the saved width and marks selected CRT:
for reselection so the next console call clears its screen at that width
(`b95b2a9:src/abi.inc:276-286`, `b95b2a9:src/pico.asm:70-139`).

Debugger offsets from the table are PICOVRB = 36 for the record version, PICOTPD
= 41 for the drawn page and PICOTPS = 42 for the shown page
(`b95b2a9:src/ram.asm:75-99`). These are state bytes rather than routine entries.

Version 4 adds no entry and keeps these offsets. It reserves VRAM
`3000h–37FFh` from console writes at every width, though those pixels need not
survive a width change. While the caller holds the claim, a PICOREG write to
register 1 records its interrupt-enable bit. Mode restoration and release keep
that bit and warm boot clears it. Writes made directly to the ports are not
recorded. A client that needs only the width can still accept version 3
(`b95b2a9:src/abi.inc:276-344`, `b95b2a9:src/pico.asm:201-236`, `b95b2a9:src/pico.asm:302-362`).

VTEST finds a version-2-or-later PICO
record, claims the chip, writes four bytes to VRAM, reads them back, releases it
and prints the buffer. Its ENTRY helper reads a word pointer, unlike COUNT's JP
entry in Chapter 14. EX (SP),HL followed by RET enters that routine with HL
restored. Chapter 24 explains the same dispatch technique. HWLIB.ASM comes from
Chapter 12. The program performs no removal so it does not recheck the saved
table's generation before these calls.

```asm
; VTEST: write four bytes to the PICO9918's VRAM and read them back through
; the graphics entries of the ROM's PICO9918 console.
BDOS	EQU	$0005
VRAM	EQU	$3000		; an address the text modes leave alone
%INCLUDE "ABI.INC"

	ORG	$0100
	CALL	CHKHW		; the numbers below hold only on ABI 6
	JP	NZ,NOTHW
	LD	DE,NAME		; the record's eight-byte name
	LD	B,2		; version 2 has the graphics entries
	LD	C,TN_FIND	; the registry's find
	CALL	TEC_SVC
	LD	DE,NONE
	JP	C,SAY		; carry: no such record, so print and end
	LD	(TABLE),HL	; good until this program exits
	LD	B,1		; claim the PICO9918
	LD	C,TN_VIDEO
	CALL	TEC_SVC
	LD	HL,VRAM		; PICOWR: BC bytes from DE to VRAM at HL
	LD	DE,DATA		; the bytes to write
	LD	BC,4
	LD	A,PICOWR	; the entry's offset in the table
	CALL	ENTRY
	LD	HL,VRAM		; PICORD: BC bytes from VRAM at HL to DE
	LD	DE,BACK		; where to put them
	LD	BC,4
	LD	A,PICORD	; the entry's offset in the table
	CALL	ENTRY
	LD	B,0		; give it back: the console's screen returns
	LD	C,TN_VIDEO
	CALL	TEC_SVC
	LD	DE,BACK		; the four bytes, as text
	JP	SAY		; prints and ends the program

; Run the table's entry at offset A, with its arguments in BC, DE and HL.
; Changes what the entry changes.
ENTRY:	PUSH	HL		; the entry's HL
	PUSH	DE		; and its DE
	LD	E,A		; DE = the offset
	LD	D,0
	LD	HL,(TABLE)
	ADD	HL,DE		; HL = the entry's word
	LD	E,(HL)
	INC	HL
	LD	D,(HL)
	EX	DE,HL		; HL = the routine
	POP	DE		; the entry's DE back
	EX	(SP),HL		; the routine goes on the stack, HL comes back
	RET			; a jump to it, with HL free

TABLE:	DW	0		; the table, once found
NAME:	DB	"PICO    "	; the record to find
NONE:	DB	"no PICO "	; printed when there is no record
	DB	"record"
	DB	13,10,"$"
DATA:	DB	"VRAM"		; the four bytes to write
BACK:	DB	"????"		; PICORD fills these four
	DB	13,10,"$"
%INCLUDE "HWLIB.ASM"
```

The following host-model run writes and reads back VRAM through the ROM
console's PICO record. It is not a physical-board result. Its preparation
is Chapter 14's `svc.img`, which holds ABI.INC and HWLIB.ASM, with VTEST's
source beside them:

```sh
node tools/tecvol.mjs put svc.img B vtest.asm --text
```

<!-- Tecos faabc28, ROM 35345e46, starter card a975c6a0: node tools/capture.mjs --card svc.img --board pico B: 'TAS VTEST' VTEST. Complete captured console transcript. -->
```text
Tecos 0.1 for TEC-1G
A: SYSTEM
B: WORK

A:SYSTEM>SHELL.SVC

A:SYSTEM>GLCD.SVC

A:SYSTEM>B:
B:WORK>TAS VTEST
VTEST.COM written

B:WORK>VTEST
VRAM

B:WORK>
```

Without a started ROM PICO console there is no PICO record. The existing program
then takes its `no PICO record` branch, including on serial-only configuration
or a PICO board with the Matrix switch disabled. A program using such a chip
directly still claims it before writing its ports.

## The font

### 15 FONT

Retired at ABI 5.2. The ROM's font is packed and has no eight-byte table to
point at, so FONT returns `TN_EBAD`, status 1, with carry and HL unchanged. It
was added in ABI 5.1 and returned the table's address
(`6c31d32:src/abi.inc:208-214`, `6c31d32:src/services.asm:633-638`). A program that
draws text uses GLYPH, service 17.

The selected font is TEC Compact from `format/font5x7.txt`, 96 characters
from `20h`. The source package checks the selected font and retained notices
(`b95b2a9:tools/lib/font-package.mjs:8-21`). The retained sources and
modifications are recorded in `format/FONT-NOTICES.txt`. The original Tecos
bitmap's upstream authorship remains unresolved
(`b95b2a9:format/FONT-NOTICES.txt:33-47`).

## The shell hook

### 16 SHELL

`TN_SHELL` sets the shell hook. HL is a shell's table, its one word `LINE`, or
0 to give the prompt back to the ROM's command processor. Before ABI 5.6, when
the ROM took the pager and history, the table had four words, `LINE`, `PAGE`,
`HREC` and `HSTORE`; the ROM still reads only the first. A table must lie in a resident's pages, at or above
`PZTOP`'s page and below the stub's page, and must not cross a page, so L is
at most `F8h`. Any other nonzero HL returns `TN_EBAD`, status 1, with carry and
the hook unchanged. Otherwise it returns HL = the table it replaced, 0 for
none, with A = 0 and carry clear. BC, IX and IY are kept and DE changes. It
makes no BDOS call (`b95b2a9:src/services.asm:577-612`, `b95b2a9:src/abi.inc:226`,
`b95b2a9:docs/shell.md:280-292`, `src/abi.inc`). Chapter 21 describes the hook's use, and
`SHELL.SVC` is its one caller on the starter card.

### 17 GLYPH

`TN_GLYPH` gives one character's rows. B is the character and HL points to
eight writable bytes. GLYPH writes the rows, top first, with the five pixels
in bits 7–3, and returns HL advanced by eight, A = 0 and carry clear. Bit 7
of B complements all eight rows, for inverse text. Codes whose low seven bits
are below `20h` give a space. DE is kept and BC changes. Stack bound: 4 bytes
(`6c31d32:src/abi.inc:229-241`, `6c31d32:src/services.asm:528-613`).

GLYPH is never a housekeeping point. The dispatcher sends service 17 to the
glyph routine before any maintenance, so a driver drawing at depth 0 is not
interrupted by the worker printing a notice through that same driver
(`6c31d32:src/services.asm:32-41`). It is a foreground call: an interrupt or NMI
handler must not use it.

The ROM holds the font packed, four bytes a glyph with two rows a byte and
the upper row in the high nibble: 384 bytes at `FONT`. The four glyphs that
light a fifth column, `#`, `$`, `+` and `7Fh`, are listed with those rows in
the eight-byte `FONTW` table (`6c31d32:tools/lib/font.mjs:40-76`). The PICO
console's pattern load and `GLCD.SVC` both take their glyphs through this
routine (`6c31d32:src/pico.asm:246-259`, `6c31d32:drivers/glcd.asm:59-66`). ABI 5.1
and earlier have no service 17 and return status 1, so this GLCD driver
refuses to install there.

## Names, pages and keys

### 18 PARSE

`TN_PARSE` is the CCP's name parser. HL points to a name, as `d:NAME.TYP`, and
DE to a 36-byte FCB, whose drive, name, type and the rest are cleared first; a
`*` fills its field with `?`. Carry means a bad name or drive. It returns HL at
the delimiter: a zero, a space, `=` or a byte a name cannot hold. AF, B and DE
change; C keeps the number. It reads and writes memory only and is never a
housekeeping point. Added at ABI minor 4. Stack bound: 10 bytes
(`src/abi.inc`).

### 19 PAGE and 20 PRMPT

`TN_PAGE` prints E through the ROM's pager, as `TYPE` and `DIR` use it: it
keeps the row and column and shows `[more]` one row short of a full screen.
Carry means the listing stopped, and `^C` also drops the rest of the command
line. Each prompt starts a page. `TN_PRMPT` prints drive E as `d:NAME`, its
volume label from the resident table, which cold boot, mount and unmount
update; it changes all registers. Both print through the BDOS's console calls
and were added at ABI minor 6 (`src/abi.inc`).

### 21 ASCII

`TN_ASCII` takes E = a decoded matrix key, row × 8 + bit, and D = Shift, 0 or 1.
It returns printable ASCII in A with carry clear, or `TN_EBAD` with carry for
another key. It follows the console's Caps Lock rules without scanning the
keyboard or touching pending console input, so a program handles control keys
and shortcuts before calling it. Stack bound: 2 bytes. Added at ABI minor 7 of
the 5 series (`src/abi.inc`, `docs/rom-services.md`).

## The character LCD's operations

Numbers 22–25 were added at ABI 6.1 and 27 at 6.3. They keep BC and DE, and a
busy timeout returns `TN_EBAD` with carry with the selected byte not sent
(`src/abi.inc`).

| C | Name | Takes | Does |
| ---: | --- | --- | --- |
| 22 | `TN_LCMD` | `B` = a controller command | Sends it. Zero and function-set commands, `20h`–`3Fh`, are refused so the controller stays connected to the bus |
| 23 | `TN_LWAIT` | nothing | Waits until the controller is ready |
| 24 | `TN_LBYTE` | `B` = a byte | Writes it raw at the current address |
| 25 | `TN_LSTR` | `HL` → a zero-ended string | Writes it; HL returns at the terminator, or at the first byte not sent after a timeout |
| 27 | `TN_LSAV` | `B` = 0 or 1, `HL` → 81 bytes | B = 0 saves the four 20-byte rows and the address, then leaves incrementing writes, the display on, the cursor off and no shift. B = 1 writes them back and restores the entry mode, display control and shift that `TN_LCMD` and the ROM last set |

A string may have sent earlier characters when a later write times out. The ROM
records the entry mode, display control and shift as commands pass through
`TN_LCMD` and its own set-up; a program that writes the command port directly
is not tracked. TBUG uses `TN_LSAV` around a stop.

Number 26, one-record file I/O at ABI 6.2 and 6.3, is retired at 6.4: it is
library code over the BDOS. A program assembles in `FILEREC.INC` from the ASM
volume, which takes the same registers and modes and leaves the error mode 0
and the DMA `0080h` (`docs/rom-services.md`).
