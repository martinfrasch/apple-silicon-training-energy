#!/usr/bin/env python3
"""Prereg v6 §4: split an alternating-workload spans.json (--design alt) into one v5-form file per workload, so that the
frozen v5 analyser (warmup_analyse.py at 2e748bd) runs unchanged on each.

Per workload W the output keeps only W's sessions (resume lead-ins of W included; the run's lead-in, session 0, is in
neither file), renumbered 1..n in run order, with meta.args.design = 'single' (the analyser takes its v5 path from that
field, warmup_analyse.py:316) and every condition label set to 'single'. Span times, roles and snapshots are copied
unchanged. meta.split records the source file's sha256 and the new -> old session map; a self-check asserts that every
span of every kept session is carried over with identical times.
Usage: python3 split_spans_by_condition.py --spans RUN/spans.json --out-dir RUN/split
"""
import argparse, copy, hashlib, json
from pathlib import Path

WORKLOADS = ('transformer', 'cnn')


def split(R, wk):
    assert R['meta']['args'].get('design') == 'alt', 'input must come from --design alt'
    old = sorted((int(s) for s, v in R['sessions'].items() if v['condition'] == wk))
    new_of = {o: i for i, o in enumerate(old, 1)}
    S = copy.deepcopy(R)
    S['meta']['args'] = dict(R['meta']['args'], design='single')
    S['meta']['conditions'] = {str(n): 'single' for n in new_of.values()}
    S['sessions'] = {str(new_of[o]): dict(copy.deepcopy(R['sessions'][str(o)]), condition='single', workload=wk) for o in old}
    S['spans'] = [dict(s, session=new_of[s['session']]) for s in R['spans'] if s['session'] in new_of]
    S['attempts'] = [dict(at=a['at'], spans=[dict(s, session=new_of[s['session']]) for s in a['spans'] if s['session'] in new_of],
                          sessions={str(new_of[int(k)]): v for k, v in a['sessions'].items() if int(k) in new_of})
                     for a in R.get('attempts', [])]
    S['meta']['split'] = dict(workload=wk, new_to_old={str(n): o for o, n in new_of.items()})
    for o, n in new_of.items():   # self-check: identical spans, in order, for every kept session
        a = [(s['item'], s['start'], s['end']) for s in R['spans'] if s['session'] == o]
        b = [(s['item'], s['start'], s['end']) for s in S['spans'] if s['session'] == n]
        assert a == b, f'span mismatch for session {o} -> {n}'
    return S


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--spans', type=Path, required=True); ap.add_argument('--out-dir', type=Path, required=True)
    a = ap.parse_args()
    raw = a.spans.read_bytes(); R = json.loads(raw); sha = hashlib.sha256(raw).hexdigest()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    for wk in WORKLOADS:
        S = split(R, wk); S['meta']['split'].update(source=str(a.spans), source_sha256=sha)
        out = a.out_dir / f'spans_{wk}.json'; tmp = out.with_suffix('.tmp')
        tmp.write_text(json.dumps(S, indent=1)); tmp.replace(out)
        print(f'{wk}: {len(S["sessions"])} sessions, {len(S["spans"])} spans -> {out}')


def _selftest():
    sess = {str(i): dict(condition='lead-in' if i == 0 else 'transformer' if i % 2 else 'cnn', status='complete',
                         role='lead-in' if i == 0 else 'analysed') for i in range(7)}
    sess['5']['role'] = 'lead-in:resume'
    spans = [dict(session=i, item=f'span:{k}', start=100.0 * i + k, end=100.0 * i + k + 0.5) for i in range(7) for k in (1, 2)]
    R = dict(meta=dict(args=dict(design='alt', k='2'), conditions={k: v['condition'] for k, v in sess.items()}, starts=[dict(pid=1)]),
             sessions=sess, spans=spans, attempts=[dict(at=0, spans=[dict(session=3, item='span:1', start=0, end=1)], sessions={'3': {}})])
    T, C = split(R, 'transformer'), split(R, 'cnn')
    assert list(T['sessions']) == ['1', '2', '3'] and T['meta']['split']['new_to_old'] == {'1': 1, '2': 3, '3': 5}
    assert T['sessions']['3']['role'] == 'lead-in:resume' and T['meta']['args']['design'] == 'single'
    assert list(C['sessions']) == ['1', '2', '3'] and C['meta']['split']['new_to_old'] == {'1': 2, '2': 4, '3': 6}
    assert all(v['condition'] == 'single' for v in {**T['sessions'], **C['sessions']}.values())
    assert T['attempts'][0]['spans'][0]['session'] == 2 and C['attempts'][0]['spans'] == []
    assert not any(s['session'] == 0 for s in T['spans'] + C['spans'])


if __name__ == '__main__':
    _selftest()
    main()
