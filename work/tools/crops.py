#!/usr/bin/env python3
"""From work/seg/NNN.json build reader packets in work/packets/NNN/:
  overview.jpg   page (max 1800px tall) with numbered line boxes
  L01.jpg ...    full-resolution crop of each line (with context above/below, target line boxed)
  lines.json     [{n, id, bbox:[x0,y0,x1,y1], baseline, boundary, fragment}] in reading order
"""
import json, sys, os
from PIL import Image, ImageDraw
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def bbox(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; return [min(xs), min(ys), max(xs), max(ys)]
def order(L, W):
    """Reading order: detect column gutters (x ranges no line box covers), then within each
    horizontal band delimited by lines spanning a gutter, read columns left to right, top to bottom."""
    cov = [0] * (W + 1)
    for l in L:
        if l['fragment']: continue
        x0, _, x1, _ = l['bbox']
        for x in range(max(0, x0), min(W, x1)): cov[x] += 1
    # gutter = run of >=25px with coverage <= 10% of the peak that lies between 15% and 85% of the width,
    # where substantial text exists on both sides
    thr = max(3, max(cov) * .1); gut = []; x = int(W * .15)
    while x < W * .85:
        if cov[x] <= thr:
            s0 = x
            while x < W * .85 and cov[x] <= thr: x += 1
            if x - s0 >= 25: gut.append((s0 + x) // 2)
        x += 1
    big = [l for l in L if not l['fragment']]
    gut = [g for g in gut if sum(1 for l in big if l['bbox'][2] < g) >= 4 and sum(1 for l in big if l['bbox'][0] > g) >= 4]
    # merge gutters closer than 300px
    g2 = []
    for g in gut:
        if g2 and g - g2[-1] < 300: continue
        g2.append(g)
    gut = g2
    def col(l):
        cx = (l['bbox'][0] + l['bbox'][2]) / 2
        return sum(1 for g in gut if cx > g)
    def spans(l):
        return any(l['bbox'][0] < g - 60 and l['bbox'][2] > g + 60 for g in gut) and not l['fragment']
    L = sorted(L, key=lambda l: l['ymid'])
    out = []; band = []
    def flush():
        for c in range(len(gut) + 1):
            out.extend(sorted([l for l in band if col(l) == c], key=lambda l: (round(l['ymid'] / 45), l['bbox'][0])))
        band.clear()
    for l in L:
        if spans(l): flush(); out.append(l)
        else: band.append(l)
    flush()
    return out

for n in sys.argv[1:] or sorted(f[:3] for f in os.listdir(f'{root}/work/seg')):
    seg = json.load(open(f'{root}/work/seg/{n}.json')); im = Image.open(f'{root}/work/full/{n}.jpg')
    W, H = im.size; L = []
    for l in seg['lines']:
        b = bbox(l['boundary']); ys = [p[1] for p in l['baseline']]
        L.append({'id': l['id'], 'bbox': b, 'baseline': l['baseline'], 'boundary': l['boundary'],
                  'ymid': sum(ys) / len(ys), 'fragment': (b[2] - b[0]) < 260})
    L = order(L, W)
    out = f'{root}/work/packets/{n}'; os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(os.path.join(out, f))
    ov = im.copy(); d = ImageDraw.Draw(ov)
    for i, l in enumerate(L, 1):
        l['n'] = i; x0, y0, x1, y1 = l['bbox']
        d.rectangle([x0, y0, x1, y1], outline=(200, 0, 0), width=5)
        d.text((max(0, x0 - 110), y0), f'{i}', fill=(0, 0, 220), font_size=70)
        pad = 140 if not l['fragment'] else 260
        c = im.crop((max(0, x0 - 60 - (200 if l['fragment'] else 0)), max(0, y0 - pad), min(W, x1 + 60 + (200 if l['fragment'] else 0)), min(H, y1 + pad))).copy()
        dc = ImageDraw.Draw(c); ox, oy = max(0, x0 - 60 - (200 if l['fragment'] else 0)), max(0, y0 - pad)
        dc.line([(p[0] - ox, p[1] - oy + 14) for p in l['baseline']], fill=(230, 60, 60), width=3)
        c.save(f'{out}/L{i:02d}.jpg', quality=88)
        del l['ymid']
    ov.thumbnail((1400, 1900)); ov.save(f'{out}/overview.jpg', quality=85)
    json.dump(L, open(f'{out}/lines.json', 'w')); print(n, len(L))
