#!/usr/bin/env python3
"""Build data/edition/NNN.json (consumed by read.html) from the best available stage for each leaf:
   work/final/NNN.json  >  work/consensus/merged/NNN.json  >  readings (fable, then astra)
Each word gets: image box, status (agreed = every LLM reader has it; adjudicated = some reader had it;
new = no reader had it; doubtful = carries (?) or [...]) and the competing readings."""
import json, os, sys, glob, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wordboxes as W
from compare import norm_tok, toks
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READERS = ['fable', 'astra']

def load(p):
    try: return json.load(open(p))
    except Exception: return None

def word_alts(final_words, other):
    """map each final word index -> the other reader's token(s) aligned to it ('' if same)"""
    B = toks(other); res = {}
    sm = difflib.SequenceMatcher(None, [norm_tok(w) for w in final_words], [norm_tok(w) for w in B], autojunk=False)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        for i in range(a0, a1):
            res[i] = None if op == 'equal' else ' '.join(B[b0:b1])
    return res

def simplify(poly, k=12):
    step = max(1, len(poly) // k); return [list(map(int, p)) for p in poly[::step]]

def build(n):
    pk = f'{root}/work/packets/{n}/lines.json'
    if not os.path.exists(pk): return None
    lines = json.load(open(pk))
    R = {r: load(f'{root}/work/readings/{r}/{n}.json') for r in READERS}
    R = {r: {int(l['n']): l for l in d['lines']} for r, d in R.items() if d}
    final = load(f'{root}/work/final/{n}.json'); stage = 'final'
    if not final:
        final = load(f'{root}/work/consensus/merged/{n}.json')
        stage = 'consensus' if final and not any(l.get('status') == 'disputed' for l in final['lines']) else 'adjudication'
    if not final and R:
        r0 = [r for r in READERS if r in R][0]
        final = {'lines': [dict(l) for l in R[r0].values()], 'page_note': ''}; stage = 'reading:' + r0
    if not final: return None
    F = {int(l['n']): l for l in final['lines']}
    DEC = {}
    for who in ('fable', 'astra'):
        d = load(f'{root}/work/consensus/{who}/{n}.json')
        for l in (d or {}).get('lines', []):
            for x in l.get('decisions') or []:
                if x.get('why') and x.get('chosen'): DEC.setdefault(int(l['n']), []).append({'c': str(x['chosen']), 'y': x['why']})
    ar = load(f'{root}/work/debate/{n}.result.json')
    for l in (ar or {}).get('lines', []):
        if l.get('why'): DEC.setdefault(int(l['n']), []).insert(0, {'c': l.get('text', ''), 'y': l['why'], 'arb': 1})
    TR = load(f'{root}/work/translation/{n}.json') or {}
    TRL = {int(l['n']): l.get('en', '') for l in TR.get('lines', [])}
    htr = {l['id']: l for l in (load(f'{root}/work/htr/{n}.json') or [])}
    g = W.load_gray(f'{root}/work/full/{n}.jpg')
    from PIL import Image
    Wd, Ht = Image.open(f'{root}/work/full/{n}.jpg').size
    out = []
    for L in lines:
        f = F.get(L['n'], {}); text = f.get('text', '') or ''
        words = toks(text)
        boxes = W.boxes_for_line(g, L, words, htr.get(L['id'])) if words else []
        alts = {r: word_alts(words, R[r].get(L['n'], {}).get('text', '')) for r in R}
        ws = []
        for i, w in enumerate(words):
            a = {r: alts[r].get(i) for r in R if alts[r].get(i) is not None}
            agree = sum(1 for r in R if alts[r].get(i) is None)
            if '(?)' in w or '[' in w and '...' in w or '[..' in w: s = 'doubtful'
            elif agree == len(R): s = 'agreed'
            elif agree > 0: s = 'adjudicated'
            else: s = 'new'
            ws.append({'t': w, 'b': boxes[i] if i < len(boxes) else None, 's': s, 'alt': a})
        out.append({'n': L['n'], 'bbox': L['bbox'], 'poly': simplify(L['boundary']), 'text': text,
                    'conf': f.get('conf'), 'status': f.get('status'), 'fragment': L['fragment'],
                    'note': f.get('note') or f.get('flag') or '',
                    'translation': TRL.get(L['n'], ''),
                    'readings': {**{r: R[r].get(L['n'], {}).get('text', '') for r in R},
                                 'htr': htr.get(L['id'], {}).get('text', '')},
                    'why': DEC.get(L['n'], []),
                    'words': ws})
    doc = {'page': n, 'stage': stage, 'width': Wd, 'height': Ht, 'readers': list(R),
           'page_note': final.get('page_note', ''), 'lines': out}
    os.makedirs(f'{root}/data/edition', exist_ok=True)
    json.dump(doc, open(f'{root}/data/edition/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    st = {}
    for l in out:
        for w in l['words']: st[w['s']] = st.get(w['s'], 0) + 1
    return stage, st

def index():
    import datetime
    leaves, words, agreed = {}, 0, 0
    text_leaves = 0
    for d in sorted(glob.glob(f'{root}/work/packets/*')):
        n = os.path.basename(d)
        if any(not l['fragment'] for l in json.load(open(f'{d}/lines.json'))): text_leaves += 1
    for f in sorted(glob.glob(f'{root}/data/edition/[0-9][0-9][0-9].json')):
        E = json.load(open(f)); ws = [w for l in E['lines'] for w in l['words']]
        a = sum(1 for w in ws if w['s'] == 'agreed'); d = sum(1 for w in ws if w['s'] == 'doubtful')
        leaves[E['page']] = {'stage': E['stage'], 'words': len(ws), 'agreed': a, 'doubtful': d}
        words += len(ws); agreed += a
    json.dump({'updated': datetime.date.today().isoformat(), 'text_leaves': text_leaves, 'words': words,
               'agreed': agreed, 'leaves': leaves}, open(f'{root}/data/edition/index.json', 'w'), indent=0)

if __name__ == '__main__':
    ns = sys.argv[1:] or sorted(os.path.basename(d) for d in glob.glob(f'{root}/work/packets/*'))
    for n in ns: print(n, build(n))
    index()
