#!/usr/bin/env python3
"""work/final/NNN.json = settled consensus + review changes with conf >= 0.75 (whose 'old' still matches).
Lower-confidence proposals are kept as notes on the line ('reviewer suggests: ...')."""
import json, os, sys
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for n in sys.argv[1:]:
    M = json.load(open(f'{root}/work/consensus/merged/{n}.json')); R = json.load(open(f'{root}/work/review/{n}.json'))
    by = {l['n']: l for l in M['lines']}; acc = sug = 0
    for c in R.get('changes', []):
        l = by.get(int(c['n']))
        if not l: continue
        if c.get('conf', 0) >= 0.75 and (c.get('old', '').split() == l['text'].split() or not c.get('old')):
            l.setdefault('history', []).append({'stage': 'review', 'old': l['text'], 'why': c.get('why', '')})
            l['text'] = c['new']; l['status'] = 'uncertain' if '(?)' in c['new'] or '[..' in c['new'] else 'reviewed'
            l['conf'] = max(l.get('conf') or 0, c['conf']); acc += 1
        else:
            l['note'] = ((l.get('note') or '') + f" reviewer suggests: {c.get('new')} ({c.get('why', '')})").strip(); sug += 1
    M['review'] = {'reviewer': R.get('reviewer'), 'accepted': acc, 'suggested': sug, 'note': R.get('note', '')}
    os.makedirs(f'{root}/work/final', exist_ok=True)
    json.dump(M, open(f'{root}/work/final/{n}.json', 'w'), ensure_ascii=False, indent=1)
    print(n, 'accepted', acc, 'suggested', sug)
