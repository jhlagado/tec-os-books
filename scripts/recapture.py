#!/usr/bin/env python3
"""Rerun the Tecos book's capture recipes and report which blocks still match.

  python3 scripts/recapture.py --tecos DIR --cards DIR [--pin TEXT] [--apply]
                               [--force FILE:LINE,...] [--only FILE,...] [--diff]
                               [BOOKDIR]

Every block whose comment holds a `node tools/capture.mjs ...` recipe is run in
the built Tecos checkout DIR (npm run build && npm run media), and its output is
compared with the block. A recipe's `--card NAME.img` is read from the cards
folder, which scripts/cards.py builds, unless the chapter makes it: each
chapter's `sh` blocks that make a card or its inputs (cp, printf to a file,
node --input-type, tecvol create, put or era) are run in order, as the reader types them, in a scratch folder holding
the Tecos checkout's tools, dist and programs (inside its build folder) and
every listing in the book
whose first line is `; NAME:`, `; NAME.ASM:` or `; NAME.SVC:`, saved as name.asm. A capture
after such a block uses the card it made. A block whose comment says it is
host-tool output is compared with what the sh block just above it printed,
standard error after standard output; sh blocks that only read a card with
tecvol (dir, info, verify, get) or od, sha256sum, wc, cat or cmp are run
for that. A chapter in PRELUDE first runs
another chapter's section, for a card made there. Each block is reported as:

  identical      the output is the block, byte for byte
  prompt-banner  only the prompt (A> or A:SYSTEM>), the power-on drive list or
                 the banner's name differ
  changed        the output differs in substance: check the prose, then --force
  excerpt        the comment says the block is an excerpt, and its lines appear
                 together in the run's output, escape sequences removed;
                 --apply updates its pin
  excerpt-missing  they do not: recapture it by hand
  error          the recipe does not run (a missing card, or a changed card)
  historical     the pin says `historical`: an older firmware's evidence, kept

With --apply, identical and prompt-banner blocks, and any FILE:LINE (the
comment's line) named by --force, are replaced by the new output, and their
comment's leading pin (the text before the recipe) becomes --pin. Screens are
the machine's output: never edit one by hand, run its recipe.
"""

import argparse
import difflib
import glob
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter

RECIPE = re.compile(r'^(<!--\s*)(.*?)(:\s*)(node tools/capture\.mjs.*?)(\.\s+[A-Z][^>]*?)?(\s*-->)\s*$')


def norm(lines):
    out = []
    for line in lines:
        line = re.sub(r'\b([A-P]):[A-Z0-9]*>', r'\1>', line.rstrip()).replace('TEC-OS 0.1', 'Tecos 0.1')
        if re.match(r'^[A-P]: \S+$', line):
            continue
        out.append(line)
    while out and out[-1] == '':
        out.pop()
    while out and out[0] == '':
        out.pop(0)
    return out


LISTING = re.compile(r'^```asm\n; ([A-Z][A-Z0-9]*)(?:\.(?:SVC|ASM))?(?: [A-Z]+)?:', re.M)
SETUP = re.compile(r'dist/starter\.img|tecvol\.mjs (create|put|era)|^printf .*>|node --input-type|^cp ', re.M)
# A chapter that uses a card another chapter's section makes: its sh blocks run first.
READER_CARDS = ('saved-banner-card.img',)
READS = re.compile(r'tecvol\.mjs (dir|info|verify|get)|^(od|sha256sum|wc|cat|cmp) ', re.M)
HOST = re.compile(r'^<!--\s*(.*?)[:,]\s*[Hh]ost-tool output\b.*-->\s*$')
PRELUDE = {  # a heading of None runs the whole chapter's setup
    '10-read-and-write-a-file.md': ('27-build-the-rom-and-media.md', '## HELLO through TED and TAS'),
    'appendix-b-rom-services.md': ('14-write-a-resident-service.md', None),
    'appendix-h-service-file-format.md': ('14-write-a-resident-service.md', None),
}
NEVER = re.compile(r'\binstall\b|/dev/|\bnpm\b|\bgit\b|\brm\b')


def listings(book):
    """Every `; NAME:` listing in the book, as {'name.asm': text}."""
    found = {}
    for path in sorted(glob.glob(os.path.join(book, '*.md'))):
        text = open(path).read()
        for m in LISTING.finditer(text):
            body = text[m.start() + len('```asm\n'):text.index('\n```', m.end()) + 1]
            found.setdefault(m.group(1).lower() + '.asm', body)
    return found


def workdir(tecos, files, cards):
    # Inside the checkout's ignored build folder: tools that resolve includes
    # against the repository root, as makeSvc does, then see the chapter's
    # files as the reader's, who runs them from that root.
    os.makedirs(os.path.join(tecos, 'build'), exist_ok=True)
    work = tempfile.mkdtemp(prefix='recapture-', dir=os.path.join(tecos, 'build'))
    for name in ('tools', 'dist', 'programs', 'test', 'src', 'host', 'format'):
        os.symlink(os.path.join(tecos, name), os.path.join(work, name))
    os.mkdir(os.path.join(work, 'build'))
    for name in READER_CARDS:  # a card the reader brings, never made by a chapter
        if os.path.exists(os.path.join(cards, name)):
            os.symlink(os.path.join(cards, name), os.path.join(work, name))
    for name, text in files.items():  # where a recipe saves them: the root or build/
        open(os.path.join(work, name), 'w').write(text)
        open(os.path.join(work, 'build', name), 'w').write(text)
    return work


def setup(block, work):
    """Run a chapter's sh block that makes a card or reads one with tecvol.
    Returns (the error or None, the lines it printed, standard error after
    standard output, or None when the block was not run)."""
    text = '\n'.join(block)
    if not (SETUP.search(text) or READS.search(text)) or NEVER.search(text):
        return None, None
    p = subprocess.run(['bash', '-c', text], cwd=work, capture_output=True, text=True, timeout=300)
    printed = (p.stdout + p.stderr).rstrip('\n').split('\n') if (p.stdout + p.stderr).strip() else []
    if p.returncode and not READS.search(text):
        return why(p.stderr), printed
    return None, printed


def why(stderr):
    """The line of a failed command's stderr that says what went wrong."""
    lines = [line.strip() for line in stderr.strip().split('\n') if line.strip()]
    for line in lines:
        if re.search(r'Error\b|error:|^tecvol:|^capture:', line):
            return line[:200]
    return (lines or [''])[-1][:200]


def card(name, work, cards):
    made = os.path.join(work, name)
    return made if os.path.exists(made) else os.path.join(cards, os.path.basename(name))


def capture(cmd, tecos, cards, work, whole=False, console=False, loose=False):
    cmd = re.sub(r'--card (\S+?\.img)', lambda m: '--card ' + card(m.group(1), work, cards), cmd)
    p = subprocess.run(['bash', '-c', cmd], cwd=tecos, capture_output=True, text=True, timeout=300)
    if p.returncode:
        return None, why(p.stderr)
    out = p.stdout
    if whole:  # the block shows the console and then the LCD or screen
        pass
    elif console:  # a console transcript from a run that also dumps the screen
        out = out.split('--- screen\n', 1)[0].split('--- LCD\n', 1)[0]
    elif '--lcd' in cmd:
        out = out.split('--- LCD\n', 1)[1]
    elif '--screen' in cmd:
        out = out.split('--- screen\n', 1)[1]
    lines = []
    for raw in out.split('\n'):
        cells = []
        for ch in raw:  # a backspace rubs out the cell before it, as on a terminal
            if ch == '\x08':
                if cells:
                    cells.pop()
            else:
                cells.append(ch)
        lines.append(''.join(cells).rstrip())
    while lines and lines[-1] == '':
        lines.pop()
    if loose:  # an excerpt: drop the terminal's escape sequences and controls
        return [re.sub(r'[\x00-\x08\x0b-\x1f]', '', re.sub(r'\x1b\[[0-9;?]*[A-Za-z@]', '', line)).rstrip()
                for line in lines], None
    if any(re.search(r'[\x00-\x08\x0b-\x1f]', line) for line in lines):
        return None, 'control characters in the output'
    return lines, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tecos', required=True)
    ap.add_argument('--cards', required=True)
    ap.add_argument('--pin', default='')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--force', default='')
    ap.add_argument('--only', default='')
    ap.add_argument('--diff', action='store_true', help='print each changed block against its new output')
    ap.add_argument('book', nargs='?', default='content/tec-os')
    a = ap.parse_args()
    force = set(filter(None, a.force.split(',')))
    only = set(filter(None, a.only.split(',')))
    files = listings(a.book)
    if a.apply and not a.pin:
        ap.error('--apply needs --pin, the commit the new captures are taken on')
    report = []
    for path in sorted(glob.glob(os.path.join(a.book, '*.md'))):
        lines = open(path).read().split('\n')
        name = os.path.basename(path)
        if only and name not in only:
            continue
        work = workdir(a.tecos, files, a.cards)
        if name in PRELUDE:
            other, heading = PRELUDE[name]
            text = open(os.path.join(a.book, other)).read()
            section = text if heading is None else text[text.index(heading + '\n'):]
            if heading is not None:
                section = section[:section.find('\n## ', 1) % (len(section) + 1)]
            for block in re.findall(r'^```sh\n(.*?)^```$', section, re.S | re.M):
                err, _ = setup(block.rstrip('\n').split('\n'), work)
                if err:
                    report.append(('error', f'{name}:0', f'{other} setup: ' + err))
        i, changed, shift, printed = 0, False, 0, None  # shift: lines added above, so `where` is the file's own line
        while i < len(lines):
            if lines[i] == '```sh':
                j = lines.index('```', i + 1)
                err, printed = setup(lines[i + 1:j], work)
                after = next((line for line in lines[j + 1:] if line.strip()), '')
                if err and not HOST.match(after):  # a failure the book shows is not an error
                    report.append(('error', f'{name}:{i + 1 - shift}', 'setup: ' + err))
                i = j + 1
                continue
            h = HOST.match(lines[i])
            if h and i + 1 < len(lines) and lines[i + 1].startswith('```'):
                # Host-tool output: the lines the sh block above printed.
                j = lines.index('```', i + 2)
                where = f'{name}:{i + 1 - shift}'
                old = lines[i + 2:j]
                if printed is None:
                    report.append(('error', where, 'host-tool output: the block above was not run'))
                else:
                    state = 'identical' if old == printed else 'changed'
                    report.append((state, where, 'host-tool output'))
                    if a.diff and state == 'changed':
                        print(f'--- {where}')
                        print('\n'.join(difflib.unified_diff(old, printed, 'book', 'now', n=1, lineterm='')))
                    if a.apply and (state == 'identical' or where in force):
                        lines[i] = f'<!-- {a.pin}: host-tool output of the command above. -->'
                        lines[i + 2:j] = printed
                        shift += len(printed) - (j - i - 2)
                        j = i + 2 + len(printed)
                        changed = True
                i = j + 1
                continue
            m = RECIPE.match(lines[i])
            if not (m and i + 1 < len(lines) and lines[i + 1].startswith('```')):
                i += 1
                continue
            j = i + 2
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            where = f'{name}:{i + 1 - shift}'
            if 'historical' in m.group(2).lower():  # an older firmware's evidence, kept as it was
                report.append(('historical', where, m.group(4)))
                i = j + 1
                continue
            if 'excerpt' in lines[i].lower() and where not in force:
                # An excerpt matches when its lines appear together in the run.
                old = lines[i + 2:j]
                console = 'console excerpt' in lines[i].lower()
                new, err = capture(m.group(4), a.tecos, a.cards, work, False, console, loose=True)
                if new is None:
                    report.append(('error', where, err))
                else:
                    found = any(new[k:k + len(old)] == old for k in range(len(new) - len(old) + 1))
                    report.append(('excerpt' if found else 'excerpt-missing', where, m.group(4)))
                    if a.diff and not found:
                        print(f'--- {where} (excerpt not found in)')
                        print('\n'.join(new))
                    if found and a.apply:
                        lines[i] = m.group(1) + a.pin + m.group(3) + m.group(4) + (m.group(5) or '') + m.group(6)
                        changed = True
                i = j + 1
                continue
            old = lines[i + 2:j]
            whole = any(line in ('--- LCD', '--- screen') for line in old)
            console = 'console transcript' in lines[i].lower() and 'full screen' not in lines[i].lower()
            new, err = capture(m.group(4), a.tecos, a.cards, work, whole, console)
            if new is None:
                report.append(('error', where, err))
                i = j + 1
                continue
            state = 'identical' if old == new else 'prompt-banner' if norm(old) == norm(new) else 'changed'
            report.append((state, where, m.group(4)))
            if a.diff and state == 'changed':
                print(f'--- {where}')
                print('\n'.join(difflib.unified_diff(old, new, 'book', 'now', n=1, lineterm='')))
            if a.apply and (state in ('identical', 'prompt-banner') or where in force):
                lines[i] = m.group(1) + a.pin + m.group(3) + m.group(4) + (m.group(5) or '') + m.group(6)
                lines[i + 2:j] = new
                shift += len(new) - (j - i - 2)
                j = i + 2 + len(new)
                changed = True
            i = j + 1
        shutil.rmtree(work)
        if changed:
            open(path, 'w').write('\n'.join(lines))
    print(dict(Counter(r[0] for r in report)))
    for state, where, what in report:
        if state in ('changed', 'error', 'excerpt-missing'):
            print(f'{state:8} {where:42} {str(what)[:110]}')


if __name__ == '__main__':
    main()
