#!/usr/bin/env python3
"""Rerun the Tecos book's capture recipes and report which blocks still match.

  python3 scripts/recapture.py --tecos DIR --cards DIR [--pin TEXT] [--apply]
                               [--force FILE:LINE,...] [--only FILE,...] [BOOKDIR]

Every block whose comment holds a `node tools/capture.mjs ...` recipe is run in
the built Tecos checkout DIR (npm run build && npm run media), and its output is
compared with the block. A recipe's `--card NAME.img` is read from the cards
folder, which scripts/cards.py builds, unless the chapter makes it: each
chapter's `sh` blocks that write a card (cp dist/starter.img, tecvol create or
put) are run in order, as the reader types them, in a scratch folder holding
the Tecos checkout's tools, dist and programs and every listing in the book
whose first line is `; NAME:`, `; NAME.ASM:` or `; NAME.SVC:`, saved as name.asm. A capture
after such a block uses the card it made. Each block is reported as:

  identical      the output is the block, byte for byte
  prompt-banner  only the prompt (A> or A:SYSTEM>), the power-on drive list or
                 the banner's name differ
  changed        the output differs in substance: check the prose, then --force
  excerpt        the comment says the block is an excerpt: it is skipped, since
                 only part of the output is shown; recapture it by hand
  error          the recipe does not run (a missing card, or a changed card)

With --apply, identical and prompt-banner blocks, and any FILE:LINE (the
comment's line) named by --force, are replaced by the new output, and their
comment's leading pin (the text before the recipe) becomes --pin. Screens are
the machine's output: never edit one by hand, run its recipe.
"""

import argparse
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
SETUP = re.compile(r'dist/starter\.img|tecvol\.mjs (create|put|era)')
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


def workdir(tecos, files):
    work = tempfile.mkdtemp(prefix='recapture-')
    for name in ('tools', 'dist', 'programs'):
        os.symlink(os.path.join(tecos, name), os.path.join(work, name))
    os.mkdir(os.path.join(work, 'build'))
    for name, text in files.items():
        open(os.path.join(work, name), 'w').write(text)
    return work


def setup(block, work):
    """Run a chapter's card-making sh block; None, or the error."""
    text = '\n'.join(block)
    if not SETUP.search(text) or NEVER.search(text):
        return None
    p = subprocess.run(['bash', '-ec', text], cwd=work, capture_output=True, text=True, timeout=300)
    return None if p.returncode == 0 else (p.stderr.strip().split('\n') or [''])[-1][:200]


def card(name, work, cards):
    made = os.path.join(work, name)
    return made if os.path.exists(made) else os.path.join(cards, os.path.basename(name))


def capture(cmd, tecos, cards, work):
    cmd = re.sub(r'--card (\S+?\.img)', lambda m: '--card ' + card(m.group(1), work, cards), cmd)
    p = subprocess.run(['bash', '-c', cmd], cwd=tecos, capture_output=True, text=True, timeout=300)
    if p.returncode:
        return None, p.stderr.strip().split('\n')[-1][:200]
    out = p.stdout
    if '--lcd' in cmd:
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
        work = workdir(a.tecos, files)
        i, changed = 0, False
        while i < len(lines):
            if lines[i] == '```sh':
                j = lines.index('```', i + 1)
                err = setup(lines[i + 1:j], work)
                if err:
                    report.append(('error', f'{name}:{i + 1}', 'setup: ' + err))
                i = j + 1
                continue
            m = RECIPE.match(lines[i])
            if not (m and i + 1 < len(lines) and lines[i + 1].startswith('```')):
                i += 1
                continue
            j = i + 2
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            where = f'{name}:{i + 1}'
            if 'excerpt' in lines[i].lower() and where not in force:
                report.append(('excerpt', where, m.group(4)))
                i = j + 1
                continue
            new, err = capture(m.group(4), a.tecos, a.cards, work)
            if new is None:
                report.append(('error', where, err))
                i = j + 1
                continue
            old = lines[i + 2:j]
            state = 'identical' if old == new else 'prompt-banner' if norm(old) == norm(new) else 'changed'
            report.append((state, where, m.group(4)))
            if a.apply and (state in ('identical', 'prompt-banner') or where in force):
                lines[i] = m.group(1) + a.pin + m.group(3) + m.group(4) + (m.group(5) or '') + m.group(6)
                lines[i + 2:j] = new
                j = i + 2 + len(new)
                changed = True
            i = j + 1
        shutil.rmtree(work)
        if changed:
            open(path, 'w').write('\n'.join(lines))
    print(dict(Counter(r[0] for r in report)))
    for state, where, what in report:
        if state in ('changed', 'error'):
            print(f'{state:8} {where:42} {str(what)[:110]}')


if __name__ == '__main__':
    main()
