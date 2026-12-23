#!/usr/bin/env python3
"""Locate each transcribed word on the image.
For every line: ink projection in the x-height band along the kraken baseline gives candidate inter-word
gaps; CATMuS HTR character cuts (aligned to the final text) give expected word-boundary positions;
a monotone DP picks one gap per boundary (close to the expected position, wide gaps preferred).
Usage: wordboxes.py NNN 'text of line' ... (library: boxes_for_line(img, line, text, htr))"""
import json, os, re, sys, difflib, unicodedata
import numpy as np
from PIL import Image, ImageDraw

def _n(s):
    s = unicodedata.normalize('NFKD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9 ]', '', s.replace('v', 'u').replace('j', 'i').replace('y', 'i'))

def base_y(baseline, x):
    pts = sorted(baseline)
    if x <= pts[0][0]: return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)
    return pts[-1][1]

def ink_profile(gray, line, up=48, down=6):
    x0 = max(0, min(p[0] for p in line['boundary'])); x1 = min(gray.shape[1] - 1, max(p[0] for p in line['boundary']))
    prof = np.zeros(x1 - x0 + 1)
    for i, x in enumerate(range(x0, x1 + 1)):
        y = int(base_y(line['baseline'], x)); col = gray[max(0, y - up):y + down, x]
        prof[i] = col.size and np.sum(col < THR)
    return x0, prof

def gaps(prof, minw=6):
    ink = prof > 1; out = []; i = 0; n = len(prof)
    while i < n:
        if not ink[i]:
            j = i
            while j < n and not ink[j]: j += 1
            if i > 0 and j < n and j - i >= minw: out.append(((i + j) / 2, j - i))
            i = j
        else: i += 1
    return out

def boxes_for_line(gray, line, words, htr=None):
    global THR
    x0, prof = ink_profile(gray, line)
    nz = np.nonzero(prof > 1)[0]
    if not len(words): return []
    if len(nz) == 0: s, e = 0, len(prof) - 1
    else: s, e = nz[0], nz[-1]
    # expected boundaries: proportional to character count ...
    lens = [max(1, len(_n(w)) or 1) for w in words]; tot = sum(lens) + 0.8 * (len(words) - 1)
    exp = []; acc = 0
    for L in lens[:-1]: acc += L + 0.4; exp.append(s + (e - s) * acc / tot); acc += 0.4
    # ... refined by HTR character positions where the HTR agrees with the text
    if htr and htr.get('text') and htr.get('cuts'):
        ht = htr['text']; hn = _n(ht); tn = _n(' '.join(words))
        # map normalised index -> original htr index
        idx = [i for i, c in enumerate(unicodedata.normalize('NFKD', ht.lower())) ]  # approx
        sm = difflib.SequenceMatcher(None, tn, hn, autojunk=False)
        pos = {}
        for a, b, size in sm.get_matching_blocks():
            for k in range(size): pos[a + k] = b + k
        hx = []
        for c in htr['cuts']:
            xs = [p[0] for p in c] if c else [0]; hx.append((min(xs) + max(xs)) / 2)
        if len(hx) >= len(hn) * 0.8 and hx:
            ci = 0
            for bi, w in enumerate(words[:-1]):
                ci += len(_n(w))  # index of the space after word bi in tn
                l, r = pos.get(ci - 1), pos.get(ci + 1)
                if l is not None and r is not None and r > l and r < len(hx):
                    exp[bi] = ((hx[min(l, len(hx) - 1)] + hx[r]) / 2) - x0
                ci += 1
    G = gaps(prof)
    G = [g for g in G if s < g[0] < e]
    m = len(words) - 1
    if m == 0: cuts = []
    elif len(G) < m: cuts = exp
    else:
        # DP: choose m increasing gaps minimising distance to expectation, rewarding width
        INF = 1e18; scale = (e - s) / max(1, len(words)) + 1
        cost = lambda bi, gi: abs(G[gi][0] - exp[bi]) / scale - 0.6 * min(G[gi][1], 60) / 60
        D = [[INF] * len(G) for _ in range(m)]; P = [[-1] * len(G) for _ in range(m)]
        for gi in range(len(G)): D[0][gi] = cost(0, gi)
        for bi in range(1, m):
            best, bj = INF, -1
            for gi in range(len(G)):
                if gi - 1 >= 0 and D[bi - 1][gi - 1] < best: best, bj = D[bi - 1][gi - 1], gi - 1
                if bj >= 0: D[bi][gi] = best + cost(bi, gi); P[bi][gi] = bj
        gi = int(np.argmin(D[m - 1])); sel = []
        for bi in range(m - 1, -1, -1): sel.append(gi); gi = P[bi][gi]
        cuts = [G[g][0] for g in reversed(sel)]
    edges = [s] + list(cuts) + [e]
    out = []
    for k, w in enumerate(words):
        a, b = edges[k] + x0, edges[k + 1] + x0
        ya = int(base_y(line['baseline'], (a + b) / 2))
        out.append([int(a), ya - 70, int(b), ya + 25])
    return out

THR = 140
def load_gray(path):
    global THR
    g = np.asarray(Image.open(path).convert('L')).astype(np.int16)
    THR = int(np.percentile(g, 50) - 45)   # paper is the median; ink is clearly darker
    return g
