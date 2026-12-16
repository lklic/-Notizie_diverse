#!/usr/bin/env python3
"""Fold the new edition into the site's datasets.
- data/pages.json: for every leaf with work/translation/NNN.json, replace transcription/translation/notes/entities
  (leaves not yet re-read keep their first-edition record, marked edition: 'first').
- data/glossary.json: written form (lower-case, no brackets) -> English gloss, from all translations.
- then tools/build_datasets.py + build_ragguagli.py regenerate places/routes/commodities/etc. from data/pages.json."""
import json, os, glob, re, subprocess
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pages = json.load(open(f'{root}/data/pages.json'))
gloss = {}
def key(f): return re.sub(r"[()\[\]'’.,;:]", '', f.lower().replace('(?)', '')).strip()
for p in pages:
    n = p['image']; tr = f'{root}/work/translation/{n}.json'; ed = f'{root}/data/edition/{n}.json'
    if not (os.path.exists(tr) and os.path.exists(ed)):
        p.setdefault('edition', 'first'); continue
    T = json.load(open(tr)); E = json.load(open(ed))
    txt = '\n'.join(l['text'] for l in E['lines'] if l['text'])
    p.update(edition='2026', topic=T.get('topic', p.get('topic')), section=T.get('section', p.get('section')),
             layout_note=T.get('layout_note', ''), interpretive_note=T.get('interpretive_note', ''),
             transcription_md='```\n' + txt + '\n```',
             translation_md='\n'.join(f"{l['n']}. {l['en']}" for l in T.get('lines', []) if l.get('en')),
             entities=T.get('entities', {}),
             hardest_lines='; '.join(f"l.{d.get('n')} {d.get('word')}: {d.get('comment')}" for d in T.get('reading_doubts', [])))
    for g in T.get('glossary', []):
        k = key(g.get('form', ''))
        if k and g.get('en'): gloss.setdefault(k, g['en'] + (f" ({g['lemma']})" if g.get('lemma') and key(g['lemma']) != k else ''))
json.dump(pages, open(f'{root}/data/pages.json', 'w'), ensure_ascii=False, indent=1)
json.dump(gloss, open(f'{root}/data/glossary.json', 'w'), ensure_ascii=False, indent=0)
print('re-read leaves:', sum(1 for p in pages if p.get('edition') == '2026'), 'glossary forms:', len(gloss))
env = dict(os.environ, DATA_DIR=f'{root}/data')
subprocess.run(['python3', f'{root}/tools/build_datasets.py'], env=env, check=False)
