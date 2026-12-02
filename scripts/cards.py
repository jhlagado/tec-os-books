#!/usr/bin/env python3
"""Build the cards the books' capture recipes name, from the chapters' own listings.

  python3 scripts/cards.py --tecos DIR --out DIR

Each card is the built Tecos checkout's dist/starter.img with a chapter's files
put on B: by Tecos's own tecvol, as text. The listings are read from the
chapters, so a card always holds what the reader is told to type:

  banner-plain.img    chapter 2's BANNER.ASM
  banner-broken.img   the same, with BROKEN as line 14
  banner-edited.img   the same, greeting "Hello from Tecos!"
  times-broken.img    the card's TIMES.BAS with 95 PRINT ( as file line 10
  tbug.img            the TBUG book's HELLO.ASM, STEP.ASM and FILL.ASM
  step.img            the TBUG book's STEP.ASM
  area.img            NOTES.TXT in user area 3 of WORK, for chapter 5
  line.img            chapter 9's LINE.ASM, the listing it says to save as B:LINE.ASM
  saved-banner-card.img  banner-edited.img after TAS BANNER on B:, as chapter 6's
                      reader saves it

The cards older recipes in the Tecos book name (hw.img, svc.img and the rest)
are not built yet: they are P11's LBD-3.
"""

import argparse
import os
import re
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def listing(chapter, marker=None):
    text = open(os.path.join(ROOT, 'content', chapter)).read()
    if marker:
        m = re.search(re.escape(marker) + r'\s*-->\n```asm\n(.*?)```', text, re.S)
    else:
        m = re.search(r'```asm\n(.*?)```', text, re.S)
    if not m:
        raise SystemExit(f'no listing in {chapter}')
    return m.group(1)


def build(tecos, out, name, files, user=0):
    image = os.path.join(out, name)
    shutil.copy(os.path.join(tecos, 'dist', 'starter.img'), image)
    with tempfile.TemporaryDirectory() as work:
        for fname, text in files.items():
            with open(os.path.join(work, fname), 'w') as f:
                f.write(text)
            subprocess.run(['node', os.path.join(tecos, 'tools', 'tecvol.mjs'), 'put', image, 'B', fname, '--text', '--user', str(user)],
                           cwd=work, check=True, stdout=subprocess.DEVNULL)
    print(name)


def saved(tecos, out):
    """Boot banner-edited.img, run TAS BANNER on B: and keep the card it leaves."""
    script = '''
const [tecos, src, dst] = process.argv.slice(1);
const { readFileSync, writeFileSync } = await import("node:fs");
const { boot } = await import(tecos + "/test/lib/fixtures.mjs");
const image = new Uint8Array(readFileSync(src));
const m = boot(image);
m.command("B:");
if (!/BANNER.COM written/.test(m.command("TAS BANNER"))) throw new Error("TAS BANNER failed");
m.command("A:");
writeFileSync(dst, m.sdImage ?? image);
'''
    subprocess.run(['node', '--input-type=module', '-e', script, tecos, os.path.join(out, 'banner-edited.img'),
                    os.path.join(out, 'saved-banner-card.img')], check=True, stdout=subprocess.DEVNULL)
    print('saved-banner-card.img')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tecos', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    banner = listing('tec-os/02-make-a-small-program.md', 'The source the captures below assemble, put on B with tecvol put --text.')
    build(a.tecos, a.out, 'banner-plain.img', {'BANNER.ASM': banner})
    build(a.tecos, a.out, 'banner-broken.img', {'BANNER.ASM': banner + 'BROKEN\n'})
    build(a.tecos, a.out, 'banner-edited.img', {'BANNER.ASM': banner.replace('"Hello from Tecos"', '"Hello from Tecos!"')})
    times = open(os.path.join(a.tecos, 'dist', 'files', 'TIMES.BAS'), 'rb').read().split(b'\x1a')[0].decode()
    rows = times.replace('\r\n', '\n').split('\n')
    rows.insert(9, '95 PRINT (')
    build(a.tecos, a.out, 'times-broken.img', {'TIMES.BAS': '\n'.join(rows)})
    tbug = {
        'HELLO.ASM': listing('tbug/01-first-stop.md'),
        'STEP.ASM': listing('tbug/02-watch-the-stack.md'),
        'FILL.ASM': listing('tbug/04-follow-data.md'),
    }
    build(a.tecos, a.out, 'tbug.img', tbug)
    build(a.tecos, a.out, 'step.img', {'STEP.ASM': tbug['STEP.ASM']})
    build(a.tecos, a.out, 'area.img', {'NOTES.TXT': 'A note in user area 3.\n'}, user=3)
    text = open(os.path.join(ROOT, 'content', 'tec-os/09-call-tec-os.md')).read()
    after = text[text.index('Saving it as `B:LINE.ASM`'):]
    build(a.tecos, a.out, 'line.img', {'LINE.ASM': re.search(r'```asm\n(.*?)```', after, re.S).group(1)})
    saved(a.tecos, a.out)


if __name__ == '__main__':
    main()
