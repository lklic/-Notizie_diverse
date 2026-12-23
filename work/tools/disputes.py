#!/usr/bin/env python3
"""Zoomed crops of every disagreement listed in work/compare/NNN.json -> work/disputes/NNN/Lkk_dN.jpg
(located with wordboxes on the first reader's text; one word of context each side)."""
import json, os, sys, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wordboxes as W
from compare import norm_tok, toks
from PIL import Image, ImageDraw
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for n in sys.argv[1:]:
    C = json.load(open(f'{root}/work/compare/{n}.json')); readers = C['stats']['readers']
    lines = {l['n']: l for l in json.load(open(f'{root}/work/packets/{n}/lines.json'))}
    htr = {l['id']: l for l in json.load(open(f'{root}/work/htr/{n}.json'))} if os.path.exists(f'{root}/work/htr/{n}.json') else {}
    g = W.load_gray(f'{root}/work/full/{n}.jpg'); im = Image.open(f'{root}/work/full/{n}.jpg')
    out = f'{root}/work/disputes/{n}'; os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(os.path.join(out, f))
    for e in C['lines']:
        if not e['diffs']: continue
        L = lines[e['n']]; A = toks(e['readings'][readers[0]])
        bx = W.boxes_for_line(g, L, A, htr.get(L['id'])) if A else []
        k = 0
        for r in readers[1:]:
            B = toks(e['readings'][r])
            for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [norm_tok(w) for w in A], [norm_tok(w) for w in B], autojunk=False).get_opcodes():
                if op == 'equal': continue
                k += 1
                if bx:
                    i0, i1 = max(0, a0 - 1), min(len(bx), max(a1, a0 + 1) + 1)
                    x0 = min(b[0] for b in bx[i0:i1]) - 40; x1 = max(b[2] for b in bx[i0:i1]) + 40
                else:
                    x0, x1 = L['bbox'][0], L['bbox'][2]
                y0, y1 = L['bbox'][1] - 70, L['bbox'][3] + 70
                c = im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)))
                if c.width < 900: c = c.resize((c.width * 2, c.height * 2), Image.LANCZOS)
                c.save(f'{out}/L{e["n"]:02d}_d{k}.jpg', quality=90)
                e.setdefault('dispute_crops', []).append({'file': f'work/disputes/{n}/L{e["n"]:02d}_d{k}.jpg',
                    readers[0]: ' '.join(A[a0:a1]), r: ' '.join(B[b0:b1])})
    json.dump(C, open(f'{root}/work/compare/{n}.json', 'w'), ensure_ascii=False, indent=1)
    # add crop references to the md
    md = open(f'{root}/work/compare/{n}.md').read()
    for e in C['lines']:
        if e.get('dispute_crops'):
            tag = f'## Line {e["n"]}  '
            i = md.find(tag); j = md.find('\n\n', i)
            add = '\n- zoom crops: ' + ' · '.join(f'`{d["file"]}` (' + ' ≠ '.join(f'"{d[r]}"' for r in readers if r in d) + ')' for d in e['dispute_crops'])
            md = md[:j] + add + md[j:]
    open(f'{root}/work/compare/{n}.md', 'w').write(md)
    print(n, sum(len(e.get('dispute_crops', [])) for e in C['lines']), 'dispute crops')
