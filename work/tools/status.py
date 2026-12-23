#!/usr/bin/env python3
"""Stage of every leaf, derived from the files present. Prints a table; writes work/status.json."""
import json, os, glob
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
w = lambda *p: os.path.exists(os.path.join(root, 'work', *p))
rows = {}
for d in sorted(glob.glob(f'{root}/work/packets/*')):
    n = os.path.basename(d); L = json.load(open(f'{d}/lines.json')); nl = sum(1 for l in L if not l['fragment'])
    st = {'lines': len(L), 'text_lines': nl, 'htr': w('htr', f'{n}.json'),
          'read_fable': w('readings', 'fable', f'{n}.json'), 'read_astra': w('readings', 'astra', f'{n}.json'),
          'compared': w('compare', f'{n}.anon.md') and w('disputes', n),
          'adj_fable': w('consensus', 'fable', f'{n}.json'), 'adj_astra': w('consensus', 'astra', f'{n}.json'),
          'merged': w('consensus', 'merged', f'{n}.json'), 'debate': w('debate', f'{n}.md'),
          'arbitrated': w('debate', f'{n}.result.json'), 'final': w('final', f'{n}.json')}
    if nl == 0: stage = 'blank'
    elif st['final']: stage = 'final'
    elif st['merged'] and (not st['debate'] or st['arbitrated']): stage = 'consensus'
    elif st['debate']: stage = 'needs-arbiter'
    elif st['adj_fable'] or st['adj_astra']: stage = 'adjudicating'
    elif st['compared']: stage = 'needs-adjudication'
    elif st['read_fable'] or st['read_astra']: stage = 'reading'
    else: stage = 'unread'
    st['stage'] = stage; rows[n] = st
json.dump(rows, open(f'{root}/work/status.json', 'w'), indent=1)
from collections import Counter
print(Counter(r['stage'] for r in rows.values()))
for n, r in rows.items():
    if r['stage'] not in ('unread', 'blank'): print(n, r['stage'])
