#!/usr/bin/env python3
"""Merge the two independent adjudications (work/consensus/{fable,astra}/NNN.json).
Lines where both adjudicators reach the same text (normalised) -> settled.
Otherwise -> work/debate/NNN.md (anonymised A/B with their reasons + readers' texts) for a final arbiter,
and the merged file keeps both candidates until work/debate/NNN.result.json is applied.
Output: work/consensus/merged/NNN.json (lines with text, conf, status, sources) """
import json, os, sys, hashlib, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import norm_tok, toks
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = lambda p: json.load(open(p)) if os.path.exists(p) else None
def nt(s): return ' '.join(x for x in (norm_tok(w) for w in toks(s or '')) if x)

def merge(n):
    A = {r: J(f'{root}/work/consensus/{r}/{n}.json') for r in ('fable', 'astra')}
    A = {r: {int(l['n']): l for l in d['lines']} for r, d in A.items() if d}
    if len(A) < 2: return None
    order = sorted(A, key=lambda r: hashlib.md5(('adj' + n + r).encode()).hexdigest()); lab = {r: 'AB'[i] for i, r in enumerate(order)}
    cmpd = J(f'{root}/work/compare/{n}.json'); anon = J(f'{root}/work/compare/{n}.anon.json') or {}
    rl = {e['n']: e for e in cmpd['lines']} if cmpd else {}
    res = J(f'{root}/work/debate/{n}.result.json'); res = {int(l['n']): l for l in res['lines']} if res else {}
    lines, debate = [], []
    for k in sorted(set(A['fable']) | set(A['astra'])):
        f, a = A['fable'].get(k, {}), A['astra'].get(k, {})
        tf, ta = f.get('text', ''), a.get('text', '')
        same = nt(tf) == nt(ta)
        ent = {'n': k}
        if same:
            # identical modulo normalisation: keep the one with more explicit marks of doubt (conservative)
            t = tf if tf.count('(?)') + tf.count('[') >= ta.count('(?)') + ta.count('[') else ta
            ent.update(text=t, conf=round(min(f.get('conf', .5), a.get('conf', .5)), 2),
                       status='uncertain' if '(?)' in t or '[...' in t or '[..' in t else ('agreed' if f.get('status') == 'agreed' and a.get('status') == 'agreed' else 'adjudicated'),
                       sources='both adjudicators')
        elif k in res:
            r = res[k]; ent.update(text=r['text'], conf=r.get('conf', .5), status=r.get('status', 'adjudicated'), sources='debate', why=r.get('why', ''))
        else:
            ent.update(text=tf, alt=ta, conf=0.3, status='disputed', sources='unresolved')
            debate.append((k, f, a))
        ent['note'] = ' / '.join(x for x in (f.get('flag'), a.get('flag')) if x)
        lines.append(ent)
    os.makedirs(f'{root}/work/consensus/merged', exist_ok=True)
    json.dump({'page': n, 'lines': lines,
               'page_note': (A and J(f'{root}/work/consensus/fable/{n}.json').get('page_note', '')),
               'hand_notes': {r: J(f'{root}/work/consensus/{r}/{n}.json').get('hand_notes', '') for r in A}},
              open(f'{root}/work/consensus/merged/{n}.json', 'w'), ensure_ascii=False, indent=1)
    if debate:
        os.makedirs(f'{root}/work/debate', exist_ok=True)
        with open(f'{root}/work/debate/{n}.md', 'w') as fo:
            fo.write(f'# Leaf {n}: lines on which the two adjudicators still disagree ({len(debate)})\n\n'
                     'Two adjudicators (A, B) each resolved the readers\' disagreements independently. Below: their final texts and '
                     'reasons, the original blind readings (R1, R2), the machine HTR, and zoom crops. Line crop: work/packets/' + n + '/LKK.jpg\n\n')
            for k, f, a in debate:
                by = {lab['fable']: f, lab['astra']: a}
                fo.write(f'## Line {k}\n')
                for L in 'AB':
                    d = by[L]; fo.write(f'- **{L}** [{d.get("conf")}] `{d.get("text","")}`\n')
                    for dec in d.get('decisions', []) or []:
                        fo.write(f'  - {L} chose `{dec.get("chosen")}` from {dec.get("options")}: {dec.get("why","")}\n')
                    if d.get('flag'): fo.write(f'  - {L} flag: {d["flag"]}\n')
                e = rl.get(k)
                if e:
                    for r, t in e['readings'].items(): fo.write(f'- reader {anon.get(r, r)}: `{t}`\n')
                    if e.get('htr'): fo.write(f'- htr: `{e["htr"]}`\n')
                    for d in e.get('dispute_crops', []): fo.write(f'- crop: `{d["file"]}`\n')
                # diff between A and B
                ta, tb = toks(by['A'].get('text', '')), toks(by['B'].get('text', ''))
                sm = difflib.SequenceMatcher(None, [norm_tok(w) for w in ta], [norm_tok(w) for w in tb], autojunk=False)
                dd = [f'`{" ".join(ta[a0:a1])}` ≠ `{" ".join(tb[b0:b1])}`' for op, a0, a1, b0, b1 in sm.get_opcodes() if op != 'equal']
                fo.write('- **A vs B:** ' + ' | '.join(dd) + '\n\n')
    return {'lines': len(lines), 'settled': len(lines) - len(debate), 'to_debate': len(debate)}

if __name__ == '__main__':
    for n in sys.argv[1:]: print(n, merge(n))
