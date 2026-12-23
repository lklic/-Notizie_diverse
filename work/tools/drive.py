#!/usr/bin/env python3
"""Advance the re-reading pipeline by one small step. Safe to run repeatedly (cron, hourly).

1. Deterministic stages for any leaf whose inputs are ready: compare + disputes + anon, merge, edition build.
2. Submit new agent jobs through `sa submit`, within limits:
     - at most MAX_INFLIGHT jobs per model family at a time,
     - at most FABLE_PER_DAY new Fable jobs per calendar day (budget pacing over weeks),
     - finish leaves before starting new ones (arbiter > adjudication > reading).
State: work/jobs.json (label -> job id, submit time). Log: work/drive.log.
Usage: drive.py [--dry] [--no-submit]
"""
import json, os, subprocess, sys, time, datetime, fcntl
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(ROOT, 'work')
PY = os.path.expanduser('~/venvs/kraken/bin/python')   # numpy/PIL/kraken venv
SA = os.path.expanduser('~/.local/bin/sa') if os.path.exists(os.path.expanduser('~/.local/bin/sa')) else 'sa'
MAX_INFLIGHT = {'fable': 14, 'astra': 8, 'opus': 4}   # 2026-12-22: user asked to max out (double usage until Jan 3)
FABLE_PER_DAY = int(os.environ.get('FABLE_PER_DAY', 400))
ASTRA_PER_DAY = int(os.environ.get('ASTRA_PER_DAY', 400))
OPUS_PER_DAY = int(os.environ.get('OPUS_PER_DAY', 200))
DRY = '--dry' in sys.argv; NOSUB = '--no-submit' in sys.argv

def log(*a):
    line = datetime.datetime.now().strftime('%Y-%m-%d %H:%M ') + ' '.join(str(x) for x in a)
    print(line); open(os.path.join(WORK, 'drive.log'), 'a').write(line + '\n')

def run(*cmd):
    if DRY: log('DRY run', *cmd); return
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if r.returncode: log('FAILED', *cmd, r.stderr[-400:])
    return r

def ex(*p): return os.path.exists(os.path.join(WORK, *p))
def mtime(*p): return os.path.getmtime(os.path.join(WORK, *p)) if ex(*p) else 0

# ---------------------------------------------------------------- jobs bookkeeping
JF = os.path.join(WORK, 'jobs.json')
jobs = json.load(open(JF)) if os.path.exists(JF) else {}
def job_state(jid):
    try: return json.loads(subprocess.run([SA, 'status', jid], capture_output=True, text=True).stdout).get('status')
    except Exception: return 'unknown'
inflight = {'fable': 0, 'astra': 0, 'opus': 0}
for label, j in jobs.items():
    if j.get('state') in ('done', 'failed', 'cancelled'): continue
    s = job_state(j['id']); j['state'] = s
    if s in ('running', 'queued', 'waiting', 'starting', 'unknown') or (s or '').startswith('wait'):
        inflight[j['family']] += 1
    elif s != 'done': log('job', label, j['id'], 'ended as', s)
def expected(label):
    st, leaf = label.split('-')[0], label.split('-')[-1]; fam = label.split('-')[1]
    return {'read': ('readings', fam, f'{leaf}.json'), 'adj': ('consensus', fam, f'{leaf}.json'),
            'arb': ('debate', f'{leaf}.result.json'), 'trans': ('translation', f'{leaf}.json'),
            'hand': ('reference', 'HAND.md'), 'rev': ('review', f'{leaf}.json')}[st]
for label, j in jobs.items():   # finished without output -> allow a retry (at most 2 per label)
    if j.get('state') == 'done' and not ex(*expected(label)) and time.time() - j.get('at', 0) > 300:
        if j.get('retries', 0) < 2:
            log('no output from', label, j['id'], '-> retry'); j['state'] = 'failed'; j['retries'] = j.get('retries', 0) + 1
today = datetime.date.today().isoformat()
sub_today = {'fable': 0, 'astra': 0, 'opus': 0}
for j in jobs.values():
    if j.get('day') == today: sub_today[j['family']] += 1

# ---------------------------------------------------------------- deterministic stages
def leaves():
    out = []
    for n in sorted(os.listdir(os.path.join(WORK, 'packets'))):
        L = json.load(open(os.path.join(WORK, 'packets', n, 'lines.json')))
        if any(not l['fragment'] for l in L): out.append(n)
    return out
LEAVES = leaves()
for n in LEAVES:
    if ex('readings', 'fable', f'{n}.json') and ex('readings', 'astra', f'{n}.json'):
        newest = max(mtime('readings', 'fable', f'{n}.json'), mtime('readings', 'astra', f'{n}.json'), mtime('htr', f'{n}.json'))
        if mtime('compare', f'{n}.anon.md') < newest and not ex('consensus', 'fable', f'{n}.json') and not ex('consensus', 'astra', f'{n}.json'):
            log('compare', n); run('python3', 'compare.py', n); run(PY, 'disputes.py', n); run('python3', 'anon.py', n)
    if ex('consensus', 'fable', f'{n}.json') and ex('consensus', 'astra', f'{n}.json'):
        newest = max(mtime('consensus', 'fable', f'{n}.json'), mtime('consensus', 'astra', f'{n}.json'), mtime('debate', f'{n}.result.json'))
        if mtime('consensus', 'merged', f'{n}.json') < newest:
            log('merge', n); run('python3', 'merge_consensus.py', n)
    src = max(mtime('readings', 'fable', f'{n}.json'), mtime('readings', 'astra', f'{n}.json'), mtime('consensus', 'merged', f'{n}.json'), mtime('final', f'{n}.json'), mtime('translation', f'{n}.json'))
    ed = os.path.join(ROOT, 'data', 'edition', f'{n}.json')
    if src and (not os.path.exists(ed) or os.path.getmtime(ed) < src):
        log('edition', n); run(PY, 'build_edition.py', n)

for n in LEAVES:   # phase 2: apply review -> final
    if ex('review', f'{n}.json') and mtime('final', f'{n}.json') < max(mtime('review', f'{n}.json'), mtime('consensus', 'merged', f'{n}.json')):
        log('apply review', n); run('python3', 'apply_review.py', n)
        log('edition', n); run(PY, 'build_edition.py', n)
import glob as _g
_tr = [os.path.getmtime(f) for f in _g.glob(os.path.join(WORK, 'translation', '*.json'))]
_gl = os.path.join(ROOT, 'data', 'glossary.json')
if _tr and (not os.path.exists(_gl) or os.path.getmtime(_gl) < max(_tr)):
    log('site data'); run('python3', 'build_site_data.py')

# ---------------------------------------------------------------- prompts
def p_read(n, fam):
    if fam == 'fable':
        return (f"Read and follow work/protocol/READER.md exactly (in {ROOT}). Your leaf is NNN={n}. Transcribe every numbered line box of "
                f"work/packets/{n}/ by viewing the line crops (and zooming further where needed). Do NOT open anything in transcriptions/, data/, "
                f"work/readings/, work/compare/, work/consensus/ or work/debate/: this must be an independent blind reading. Write your JSON to "
                f"work/readings/fable/{n}.json (reader: \"fable-5.2\"). Do not modify any other file in the repository (scratch crops go in /tmp). "
                f"Reply with the short summary the protocol asks for.")
    return (f"Read and follow work/protocol/READER.md exactly (in {ROOT}). Your leaf is NNN={n}. Transcribe every numbered line box of "
            f"work/packets/{n}/ by viewing the line crop images (use your image viewing tool on each LKK.jpg; crop/zoom with Python PIL into "
            f"work/tmp-astra-{n}/ where needed, and delete that folder at the end). Do NOT open anything in transcriptions/, data/, work/readings/, "
            f"work/compare/, work/consensus/ or work/debate/: this must be an independent blind reading. Write your JSON to work/readings/astra/{n}.json "
            f"(reader: \"gpt-6.3-astra\"). Do not modify any other file. Reply with the short summary the protocol asks for.")

def p_adj(n, fam):
    common = (f"In {ROOT}: read and follow work/protocol/ADJUDICATOR.md exactly. Leaf NNN={n}. Use the anonymised comparison sheet "
              f"work/compare/{n}.anon.md (readers R1, R2), the dispute crops listed in it, work/packets/{n}/, work/full/{n}.jpg, "
              f"work/reference/LEXICON.md and, if present, work/reference/HAND.md. If several disagreements are only notation (e.g. expanding a "
              f"sign vs leaving it), settle on ONE consistent notation as close to what is written as possible, and state it in page_note. "
              f"Do not open work/readings/, work/compare/{n}.md, work/compare/*.json, transcriptions/ or data/. ")
    if fam == 'fable':
        return common + (f"Write your result to work/consensus/fable/{n}.json (adjudicator \"fable-5.2\") instead of the path in the protocol; "
                         f"write no other file in the repository (scratch crops go in /tmp). Reply with the summary the protocol asks for, using R1/R2.")
    return common + (f"Look at every dispute crop with your image tool: do not decide from the text alone. Write your result to "
                     f"work/consensus/astra/{n}.json (adjudicator \"gpt-6.3-astra\") instead of the path in the protocol; scratch crops in "
                     f"work/tmp-adj-astra-{n}/ (delete it at the end); write no other file. Reply with the summary the protocol asks for, using R1/R2.")

def p_arb(n, fam):
    return (f"In {ROOT}: read and follow work/protocol/ARBITER.md exactly. Leaf NNN={n}. The lines in dispute and all evidence are listed in "
            f"work/debate/{n}.md. Do not open work/readings/, work/consensus/, transcriptions/ or data/ (everything you need is in the debate file, "
            f"the crops and the images). Write work/debate/{n}.result.json (arbiter \"{'fable-5.2' if fam == 'fable' else 'gpt-6.3-astra'}\") and nothing "
            f"else in the repository" + (" (scratch crops in /tmp)." if fam == 'fable' else f" (scratch crops in work/tmp-arb-{n}/, delete at the end).") +
            " Reply with the summary the protocol asks for.")

def p_tr(n):
    return (f"In {ROOT}: read and follow work/protocol/TRANSLATOR.md exactly. Leaf NNN={n}. Input work/consensus/merged/{n}.json. "
            f"Write work/translation/{n}.json (create the folder if needed) and nothing else.")

def settled(n):
    return ex('consensus', 'merged', f'{n}.json') and (not ex('debate', f'{n}.md') or ex('debate', f'{n}.result.json')) \
        and mtime('consensus', 'merged', f'{n}.json') >= mtime('debate', f'{n}.result.json')

def p_hand():
    return (f"In {ROOT}: read and follow work/protocol/HAND.md exactly. Write only inside work/reference/.")
def p_rev(n, fam):
    return (f"In {ROOT}: read and follow work/protocol/REVIEW.md exactly. Leaf NNN={n}. Write work/review/{n}.json and nothing else in the "
            f"repository (reviewer \"{'fable-5.2' if fam == 'fable' else 'gpt-6.3-astra'}\"; scratch crops "
            + ("in /tmp)." if fam == 'fable' else f"in work/tmp-rev-{n}/, delete it at the end)."))
ALL_SETTLED = all(settled(n) for n in LEAVES)
ALL_TRANSLATED = all(ex('translation', f'{n}.json') for n in LEAVES)
if ALL_SETTLED and not ex('reference', 'CONCORDANCE.phase2'):
    log('phase 2: concordance'); run('python3', 'concordance.py')
    if not DRY: open(os.path.join(WORK, 'reference', 'CONCORDANCE.phase2'), 'w').write(today)

# ---------------------------------------------------------------- choose work
todo = []   # (priority, family, label, prompt)
if sum(settled(n) for n in LEAVES) >= 25 and not ex('reference', 'HAND.md'):   # 2026-12-22: start the hand atlas early (enough settled leaves)
    todo.append((0, 'fable', 'hand-fable-all', p_hand()))
for i, n in enumerate(LEAVES):
    if ALL_SETTLED and ALL_TRANSLATED and ex('reference', 'HAND.md') and not ex('review', f'{n}.json'):
        fam = 'astra' if int(n) % 2 == 0 else 'fable'   # the family that did NOT arbitrate this leaf
        todo.append((1, fam, f'rev-{fam}-{n}', p_rev(n, fam)))
    if settled(n) and not ex('translation', f'{n}.json'):
        todo.append((0, 'opus', f'trans-opus-{n}', p_tr(n)))
    if ex('debate', f'{n}.md') and not ex('debate', f'{n}.result.json'):
        fam = 'fable' if int(n) % 2 == 0 else 'astra'   # alternate arbiter family leaf by leaf
        todo.append((0, fam, f'arb-{fam}-{n}', p_arb(n, fam)))
    if ex('compare', f'{n}.anon.md') and ex('disputes', n):
        for fam in ('fable', 'astra'):
            if not ex('consensus', fam, f'{n}.json'): todo.append((1, fam, f'adj-{fam}-{n}', p_adj(n, fam)))
    for fam in ('fable', 'astra'):
        if not ex('readings', fam, f'{n}.json'): todo.append((2 + (0 if ex('readings', 'fable' if fam == 'astra' else 'astra', f'{n}.json') else 1), fam, f'read-{fam}-{n}', p_read(n, fam)))
todo.sort(key=lambda t: (t[0], t[2][-3:]))


CLAUDE_SEATS = ['claude:main', 'claude:andrea', 'claude:mirko', 'claude:alessandro', 'claude:gianni']   # 2026-12-22: user: leave gianmarco and remo alone
_seat_load = {}
def pick_seat():
    if not _seat_load:
        try:
            for ln in subprocess.run([SA, 'accounts'], capture_output=True, text=True).stdout.splitlines():
                d = json.loads(ln); a = d.get('account')
                if a in CLAUDE_SEATS and d.get('available') == 'yes':
                    r, m = (int(x) for x in d['running'].split('/')); _seat_load[a] = [r, m]
        except Exception: pass
        if not _seat_load: _seat_load.update({a: [0, 2] for a in CLAUDE_SEATS})
    a = min(_seat_load, key=lambda k: _seat_load[k][0] / max(_seat_load[k][1], 1))
    _seat_load[a][0] += 1
    return a + '!'

cap = {'fable': FABLE_PER_DAY, 'astra': ASTRA_PER_DAY, 'opus': OPUS_PER_DAY}
for pri, fam, label, prompt in todo:
    if NOSUB: break
    stage, leaf = label.split('-')[0], label.split('-')[-1]
    same = [j for l, j in jobs.items() if l.split('-')[0] == stage and l.split('-')[-1] == leaf
            and (stage != 'read' and stage != 'adj' or l.split('-')[1] == fam)]
    if any(j.get('state') not in ('failed', 'cancelled') for j in same): continue   # already submitted (running or done)
    if inflight[fam] >= MAX_INFLIGHT[fam] or sub_today[fam] >= cap[fam]: continue
    if fam == 'opus':
        cmd = [SA, 'submit', '-b', pick_seat(), '-m', 'opus', '-e', 'high', '-C', ROOT, '-l', label, '-t', '60', '-']
    elif fam == 'fable':
        cmd = [SA, 'submit', '-b', pick_seat(), '-m', 'claude-fable-5-2', '-e', 'high', '-C', ROOT, '-l', label, '-t', '180' if label.startswith('hand') else '90', '-']
    else:
        cmd = [SA, 'submit', '-b', 'codex', '-m', 'gpt-6.3-astra', '-e', 'xhigh' if not label.startswith('read') else 'high', '-a', 'write', '-C', ROOT, '-l', label, '-t', '90', '-']
    if DRY: log('DRY submit', label); inflight[fam] += 1; sub_today[fam] += 1; continue
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True)
    jid = (r.stdout.strip().split() or [''])[-1]
    if r.returncode or not jid: log('submit failed', label, r.stderr[-300:]); continue
    jobs[label] = {'id': jid, 'family': fam, 'day': today, 'state': 'queued', 'at': time.time(), 'retries': (jobs.get(label) or {}).get('retries', 0)}
    inflight[fam] += 1; sub_today[fam] += 1; log('submitted', label, jid)

if not DRY: json.dump(jobs, open(JF, 'w'), indent=1)
subprocess.run(['python3', 'status.py'], cwd=HERE, capture_output=True)
log('inflight', inflight, 'submitted today', sub_today, 'todo', len(todo))

# ---------------------------------------------------------------- daily commit; completion -> PR
def git(*a): return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True)
if not DRY:
    stamp = os.path.join(WORK, '.last_commit_day')
    if (open(stamp).read().strip() if os.path.exists(stamp) else '') != today:
        if git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() == 'rereading-2026':
            git('add', '-A', 'work', 'data')
            r = git('commit', '-q', '-m', f'Re-reading progress {today}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
            log('daily commit', r.returncode == 0 and 'ok' or 'nothing')
        open(stamp, 'w').write(today)
    ALL_FINAL = all(ex('final', f'{n}.json') and ex('translation', f'{n}.json') for n in LEAVES)
    if ALL_FINAL and not ex('DONE'):
        run('python3', 'build_site_data.py'); run(PY, 'build_edition.py')
        git('add', '-A'); git('commit', '-q', '-m', 'Re-reading complete: every leaf final\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>')
        p = git('push', '-u', 'origin', 'rereading-2026')
        body = ('Every leaf re-read blind by Claude Fable 5.2 and GPT-6.3 Astra, cross-adjudicated, arbitrated and reviewed with '
                'whole-book evidence (see work/PIPELINE.md). New reader: hover any word on the facsimile.\n\n'
                '🤖 Generated with [Claude Code](https://claude.com/claude-code)')
        pr = subprocess.run(['gh', 'pr', 'create', '--head', 'rereading-2026', '--title', 'New multi-model edition of the notebook',
                             '--body', body], cwd=ROOT, capture_output=True, text=True)
        log('DONE: push', p.returncode, 'PR', pr.stdout.strip() or pr.stderr[-300:])
        open(os.path.join(WORK, 'DONE'), 'w').write(today + '\n' + pr.stdout)
        subprocess.run("crontab -l | grep -v 'Notizie_diverse/work/tools/drive.sh' | grep -v 'Notizie diverse re-reading' | crontab -", shell=True)
