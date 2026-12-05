---
title: Stepping through code, registers and the stack
parent: TBUG
nav_order: 2
nav_group: First session
---

# 2. Stepping through code, registers and the stack

Stepping through `HELLO.COM` proved you could watch registers change while the console stayed untouched, but you still had to remember which instruction lived at `0103h`. On a real bug that mental map collapses quickly. A routine returns to the wrong address, a loop runs one time too many or a `POP` pulls back the wrong pair. To catch those mistakes you need the disassembled instructions and the live stack right in front of you.

## A six-byte stack target

Still on drive B (`B:WORK>`), open `STEP.ASM` in `TED` (`ted step.asm`), type these six bytes of Z80 code, save with `^S` and quit with `^Q`:

```asm
        ORG $0100
START:  LD HL,$1234
        PUSH HL
TAKE:   POP DE
        RET
```

Assemble it with `tas step` so `STEP.COM` and `STEP.TBG` land on drive B. If you run `step` on its own, nothing prints and `B:WORK>` comes right back. All of its work happens inside the CPU and on the stack, which gives you a quiet, clean target where every instruction alters one visible piece of state.

Launch it under TBUG:

```text
B:WORK>tbug step
```

TBUG stops before the first instruction and opens Code, with `>→0100 LD HL,1234` under the `START:` label.

## Six views and direct jumps

Eighty character cells cannot fit registers, disassembly, stack, memory and labels at once, so TBUG splits them into six views:

1. **`C` · Code** disassembles instructions around `PC`. Every stop opens here.
2. **`R` · Registers** shows `PC`, `SP`, the six 16-bit pairs and the flags, with the alternate `AF'` to `HL'` below them, where `Down` scrolls.
3. **`L` · Labels** lists the program's labels and symbols whenever a matching `.TBG` file is present.
4. **`S` · Stack** lists four 16-bit words starting at `SP`.
5. **`M` · Memory** displays sixteen raw bytes as four rows of four.
6. **`T` · Text** shows the same memory as characters, eight a row.

Pressing `C`, `R`, `L`, `S`, `M` or `T` jumps directly to that view from any inspection screen. `Tab` also cycles forward in that order, from Text back round to Code, and `Shift+Tab` cycles backward. Without a matching `.TBG` file, `Tab` passes Labels by. Each switch flashes the view's name (`CODE`, `STACK`, `MEMORY`) on the bottom row for about half a second before its real fourth row returns. Any key pressed during that flash clears the title immediately and acts at once, so you never wait on the banner once you know the layout.

![C, R, L, S, M and T jump directly to Code, Registers, Labels, Stack, Memory and Text while Tab and Shift+Tab cycle through them in that order. Fn+8 steps into, Fn+7 steps over and Fn+6 steps out.](/images/tbug/views.svg)

You can also jump from a selection straight to the memory it points at. In any view, `A` opens Memory at the address the selection gives: in Registers, the selected pair's value; in Code, the selected instruction's own address; in Labels, the label's address; in Stack, the word in the selected slot. `Esc` goes back to where you were before such a jump, and TBUG remembers the last four. In Code, Registers and Memory, `P` puts `PC` back in view. To leave TBUG at any time, press `Q` and confirm `Quit TBUG? Y/N` with `Y` or `Q`; any other key keeps you in TBUG. `Fn+1` opens help for the view you are in.

## Reading disassembled code

From the entry stop of `STEP`, still in Code, tap `Fn+8` once. `LD HL,$1234` runs and `PC` moves to `0103`. Code keeps its window while `PC` stays inside it, so `→` and the selection simply move down a row:

<!-- Tecos 2d2696d with TBUG 04ceb4c, starter card 00983ede: TECOS=<checkout> node scripts/tbug-capture.mjs --card tbug.img '>b:' '>tas step' '!tbug step' F8 P down down S F8 M G 8 9 F 9 Enter Esc C F8 R F5 Q Y, where tbug.img holds this book's HELLO.ASM, STEP.ASM and FILL.ASM on B. The LCD after the first F8. -->
```text
START:             .
 0100 LD HL,1234   .
→0103>PUSH HL      .
 0104 POP DE       .
```

`STEP.TBG` also names `0104` as `TAKE:`, but a label row never takes the bottom row, so it waits until the window scrolls. Press `P`. It puts `PC` on Code's top row and selects it, and `TAKE:` appears right above `0104`:

<!-- Tecos 2d2696d with TBUG 04ceb4c, starter card 00983ede: TECOS=<checkout> node scripts/tbug-capture.mjs --card tbug.img '>b:' '>tas step' '!tbug step' F8 P down down S F8 M G 8 9 F 9 Enter Esc C F8 R F5 Q Y, where tbug.img holds this book's HELLO.ASM, STEP.ASM and FILL.ASM on B. The LCD after F8 and P. -->
```text
→0103>PUSH HL      .
TAKE:              .
 0104 POP DE       .
 0105 RET          .
```

Press `Down` twice and `>` moves on to `0105` while `→` stays on `0103`, because browsing never moves `PC`.

Without a `.TBG` file, `0104 POP DE` sits directly below `0103 PUSH HL`. Numbers in Code are hexadecimal with no `$` prefix, except that a jump to an unlabelled address within a `JR`'s reach shows its distance in decimal, as `DJNZ -2`. Two markers keep selection and execution separate so neither ever hides the other: `→` in the first column marks `PC`, and `>` after the address marks the row you are browsing. On `0103`, both sit together as `→0103>PUSH HL`. The column of dots at the right edge is the four flags, as in Registers.

`Up` and `Down` move `>` through decoded instructions and scroll freely before or after `PC` without changing where the program stopped. Near `PC`, stepping backwards lands cleanly on instruction starts. Farther back, TBUG works out instruction boundaries from the preceding bytes. Whenever you have scrolled away and want to snap straight back to `PC`, press `P`: it brings `>` back to `PC` and puts `PC` on the top row.

Long instructions that run past twenty columns end with `>` at the right edge. With such a line selected, `Right` shows more of it, four columns at a time, and `Left` goes back; the same instruction stays selected. On a line that is not cut off, `Left` and `Right` do nothing.

Scroll one row past `0105 RET` and you will see `0106 NOP`. A Z80 keeps code and data in the same flat address space, so a disassembler keeps turning whatever bytes follow your program into instructions. Zeros come out as `NOP`, and in `HELLO.COM` the `'H'` (`48h`) of `"Hello from Tecos"` comes out as `LD C,B`. Keeping track of where your code ends keeps trailing bytes from throwing you off.

## Watching the stack move

With `PUSH HL` lined up at `0103h`, press `S` to open Stack:

<!-- Tecos 2d2696d with TBUG 04ceb4c, starter card 00983ede: TECOS=<checkout> node scripts/tbug-capture.mjs --card tbug.img '>b:' '>tas step' '!tbug step' F8 P down down S F8 M G 8 9 F 9 Enter Esc C F8 R F5 Q Y, where tbug.img holds this book's HELLO.ASM, STEP.ASM and FILL.ASM on B. The LCD after S. -->
```text
SP 89FB>8D5C       .
   89FD F8C3       .
   89FF C38C       .
   8A01 E685       .
```

Stack displays four 16-bit words starting at `SP`, with `>` after the selected slot's address. That top word, `8D5C` at `89FBh`, is the exit address TBUG pushed before starting `STEP.COM` so `RET` lands back inside TBUG. Your exact address depends on the build and resident services, so keep an eye on your own starting `SP`.

You do not need to switch back to Registers to step. Tap `Fn+8` right here in Stack and watch `PUSH HL` execute in place:

<!-- Tecos 2d2696d with TBUG 04ceb4c, starter card 00983ede: TECOS=<checkout> node scripts/tbug-capture.mjs --card tbug.img '>b:' '>tas step' '!tbug step' F8 P down down S F8 M G 8 9 F 9 Enter Esc C F8 R F5 Q Y, where tbug.img holds this book's HELLO.ASM, STEP.ASM and FILL.ASM on B. The LCD after the F8 in Stack. -->
```text
SP 89F9>1234       .
   89FB 8D5C       .
   89FD F8C3       .
   89FF C38C       .
```

On a Z80, the stack grows downwards. Pushing a 16-bit pair subtracts two from `SP` and stores the value at the new lower address. `SP` dropped from `89FB` to `89F9`, `1234` appeared on row 1 and TBUG's return address `8D5C` slid down to row 2. Whenever `SP` moves, Stack resets `>` to the top slot so pushes and pops jump out at you.

In Stack, `Enter` would edit the selected word and `A` would open Memory at the address the word holds. To see the slot's own bytes, press `M` for Memory, then `G`, type `89F9` and press `Enter`:

<!-- Tecos 2d2696d with TBUG 04ceb4c, starter card 00983ede: TECOS=<checkout> node scripts/tbug-capture.mjs --card tbug.img '>b:' '>tas step' '!tbug step' F8 P down down S F8 M G 8 9 F 9 Enter Esc C F8 R F5 Q Y, where tbug.img holds this book's HELLO.ASM, STEP.ASM and FILL.ASM on B. The LCD after Enter, Memory at 89F9. -->
```text
 89EC 00 00 00 00  .
 89F0 00 00 00 00  .
 89F4 00 00 00 00  .
 89F8 00>34 12 5C  .
```

The first two bytes read `34 12`, not `12 34`. Because the Z80 is little-endian, the low byte (`34h`) sits at the lower address (`89F9h`) and the high byte (`12h`) sits above it (`89FAh`). Memory shows four bytes a row from an address divisible by four, so `89F9h` is the second byte of the `89F8` row, with `>` before it. Stack pairs those bytes back into 16-bit words because `PUSH`, `POP`, `CALL` and `RET` work on words. Memory shows raw bytes in ascending address order. Both views read the exact same RAM through two different lenses.

![Fn+8 executes PUSH HL, moving SP down two bytes from 89FBh to 89F9h. Stack displays the word 1234 while Memory displays the bytes in address order as 34 12.](/images/tbug/stack-step.svg)

Press `C` to return to Code, where `→` now sits on `0104 POP DE`. Tap `Fn+8` to execute the pop, then press `R` to return to Registers. `DE` holds `1234`, `HL` still holds `1234` and `SP` has returned to `89FB`. Press `Fn+5` to let `RET` end `STEP.COM` (`Program ended`), then `Q` and `Y` to return to `B:WORK>`.

## Stepping into, over and out of calls

Tapping `Fn+8` one instruction at a time works on six bytes, not when your code calls a print helper or the BDOS. Stepping into a routine that formats a string would trap you in hundreds of instructions you already trust. TBUG places three stepping scopes side by side on `Fn+8`, `Fn+7` and `Fn+6`:

- **`Fn+8` (Step Into):** Executes one instruction. On a `CALL` inside your program, TBUG stops at the routine's first instruction so you can trace inside it. On `RST 08h` to `RST 28h` it steps into the restart: `PC` shows the slot's entry in page zero, with the return address on the stack. `RST 0` and `RST 38h` are stepped over. TBUG will not step `RST 30h`, which it uses for breakpoints: it says `RST 30h` and stays put.
- **`Fn+7` (Step Over):** Runs a `CALL` or a restart at full speed until it returns and stops on the instruction right after it. On any other instruction, it acts just like `Fn+8`.
- **`Fn+6` (Step Out):** Steps over nested calls until a `RET` lifts `SP` above its starting value, then shows the number of steps on the bottom row. If a routine loops for a long time before returning, any key interrupts the trace and hands control back.

`Fn+5` to `Fn+8` all wait for every key to be released before resuming the CPU. That release guard prevents a debugger keypress from leaking into a program polling the matrix keyboard.

_Checked against Tecos `2d2696d` with TBUG `04ceb4c`, on the starter card in the emulated TEC-1G, 1 December 2026._
