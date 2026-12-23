#!/usr/bin/env python3
"""Write work/compare/NNN.anon.md: compare sheet with reader names replaced by R1/R2/... (mapping varies by
leaf, stored in work/compare/NNN.anon.json) so adjudicators cannot favour their own model family."""
import json, os, re, sys, hashlib
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for n in sys.argv[1:]:
    C = json.load(open(f'{root}/work/compare/{n}.json')); rs = C['stats']['readers']
    order = sorted(rs, key=lambda r: hashlib.md5((n + r).encode()).hexdigest())
    m = {r: f'R{i+1}' for i, r in enumerate(order)}
    md = open(f'{root}/work/compare/{n}.md').read()
    for r, a in m.items():
        md = re.sub(rf'\b{r}\b', a, md)
    md = re.sub(r'Readers: .*', 'Readers: ' + ', '.join(sorted(m.values())) + ' (independent; anonymised) + CATMuS HTR (machine, low weight)', md)
    open(f'{root}/work/compare/{n}.anon.md', 'w').write(md); json.dump(m, open(f'{root}/work/compare/{n}.anon.json', 'w'))
    print(n, m)
