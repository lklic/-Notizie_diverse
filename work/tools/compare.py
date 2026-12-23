#!/usr/bin/env python3
"""Align independent readings of a leaf line by line and list the disagreements.
Inputs : work/readings/<reader>/NNN.json  (any number of readers)
         work/htr/NNN.json                (CATMuS HTR, matched to packet lines by kraken line id)
Output : work/compare/NNN.json  {lines:[{n, readings:{reader:text}, agreement, diffs:[...]}], stats}
         work/compare/NNN.md    human/agent-readable table of disagreements
"""
import json, os, re, sys, glob, difflib, unicodedata
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def norm_tok(t):
    t = unicodedata.normalize('NFKD', t)
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    t = t.replace('(?)', '').replace('ſ', 's')
    t = re.sub(r'[()\[\]{}⟨⟩<>\\/·.,;:!?\'"‘’“”]', '', t)
    t = t.replace('v', 'u').replace('j', 'i').replace('y', 'i').replace('k', 'ch')
    t = re.sub(r'(.)\1+', r'\1', t)          # double letters are notoriously unstable
    return t
def toks(s): return [w for w in s.split() if w.strip()]
def ntoks(s): return [x for x in (norm_tok(w) for w in toks(s)) if x]

def compare(n):
    R = {}
    for f in sorted(glob.glob(f'{root}/work/readings/*/{n}.json')):
        r = os.path.basename(os.path.dirname(f))
        try: d = json.load(open(f))
        except Exception as e: print('bad json', f, e); continue
        R[r] = {int(l['n']): l for l in d.get('lines', [])}
    lines = json.load(open(f'{root}/work/packets/{n}/lines.json'))
    htr = {}
    if os.path.exists(f'{root}/work/htr/{n}.json'):
        htr = {l['id']: l['text'] for l in json.load(open(f'{root}/work/htr/{n}.json'))}
    readers = sorted(R)
    out = []
    for L in lines:
        k = L['n']; rd = {r: R[r].get(k, {}).get('text', '') for r in readers}
        conf = {r: R[r].get(k, {}).get('conf') for r in readers}
        notes = {r: R[r].get(k, {}).get('note', '') for r in readers if R[r].get(k, {}).get('note')}
        ent = {'n': k, 'readings': rd, 'conf': conf, 'notes': notes, 'htr': htr.get(L['id'], '')}
        # pairwise agreement on normalised tokens (LLM readers only), char-level
        sims = []
        for i in range(len(readers)):
            for j in range(i + 1, len(readers)):
                a, b = ' '.join(ntoks(rd[readers[i]])), ' '.join(ntoks(rd[readers[j]]))
                sims.append(difflib.SequenceMatcher(None, a, b).ratio() if (a or b) else 1.0)
        ent['agreement'] = round(min(sims), 3) if sims else None
        # token-level diffs against the first reader
        diffs = []
        if len(readers) >= 2:
            A = toks(rd[readers[0]]); An = [norm_tok(w) for w in A]
            for r in readers[1:]:
                B = toks(rd[r]); Bn = [norm_tok(w) for w in B]
                for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, An, Bn, autojunk=False).get_opcodes():
                    if op != 'equal':
                        diffs.append({readers[0]: ' '.join(A[a0:a1]), r: ' '.join(B[b0:b1])})
        ent['diffs'] = diffs
        out.append(ent)
    ag = [e['agreement'] for e in out if e['agreement'] is not None]
    stats = {'readers': readers, 'lines': len(out), 'mean_agreement': round(sum(ag) / len(ag), 3) if ag else None,
             'lines_identical': sum(1 for e in out if not e['diffs']), 'n_diffs': sum(len(e['diffs']) for e in out)}
    os.makedirs(f'{root}/work/compare', exist_ok=True)
    json.dump({'page': n, 'stats': stats, 'lines': out}, open(f'{root}/work/compare/{n}.json', 'w'), ensure_ascii=False, indent=1)
    with open(f'{root}/work/compare/{n}.md', 'w') as f:
        f.write(f'# Leaf {n}: comparison of independent readings\n\nReaders: {", ".join(readers)} (+ CATMuS HTR, machine, low weight)\n\n')
        f.write(f'Mean agreement {stats["mean_agreement"]}; identical lines {stats["lines_identical"]}/{stats["lines"]}; token disagreements {stats["n_diffs"]}\n\n')
        for e in out:
            f.write(f'## Line {e["n"]}  (agreement {e["agreement"]})\n')
            for r in readers: f.write(f'- **{r}** [{e["conf"].get(r)}]: `{e["readings"][r]}`\n')
            if e['htr']: f.write(f'- *htr*: `{e["htr"]}`\n')
            for r, t in e['notes'].items(): f.write(f'  - note {r}: {t}\n')
            if e['diffs']: f.write('- disagreements: ' + ' | '.join(' ≠ '.join(f'`{v}`' for v in d.values()) for d in e['diffs']) + '\n')
            f.write('\n')
    return stats

if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, compare(n))
