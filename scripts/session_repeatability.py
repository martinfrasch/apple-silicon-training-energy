"""Post hoc session-to-session repeatability of GPU energy per span (preprint, Discussion).

For each workload: per primary session, the mean GPU energy of spans 7-14 (sessions with all 8 spans);
reports the SD of its log across sessions (a relative SD). Reads the frozen analysis outputs only.
Usage: python3 session_repeatability.py OUT.json
"""
import json, math, statistics as st, sys, hashlib, subprocess
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder

RUN = WORK / 'run.noindex'
INPUTS = {'experiment2_transformer': RUN / 'v5_2026-11-22/analysis_v5.json',
          'experiment3_transformer': RUN / 'v6_2026-11-25/split/analysis_transformer.json',
          'experiment3_cnn': RUN / 'v6_2026-11-25/split/analysis_cnn.json'}


def level_sd(path):
    a = json.load(open(path)); prim = set(a['analysis_sets']['primary']); e = {}
    for r in a['spans']:
        it = r['item']
        if it.startswith('span:') and 7 <= int(it[5:]) <= 14 and r['session'] in prim:
            e.setdefault(r['session'], []).append(r['gpu_j'])
    x = [math.log(st.mean(v)) for v in e.values() if len(v) == 8]
    return {'n_sessions': len(x), 'sd_log': st.stdev(x), 'sd_percent': 100 * st.stdev(x)}


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    git = lambda *c: subprocess.run(['git', '-C', str(root), *c], capture_output=True, text=True).stdout.strip()
    out = {'script': str(Path(__file__).resolve().relative_to(root)), 'git_hash': git('rev-parse', 'HEAD'),
           'git_dirty': git('status', '--porcelain', 'scripts/energy_instrument').splitlines(),
           'label': 'POST HOC, descriptive', 'measure': 'GPU energy, mean of spans 7-14 per primary session',
           'inputs': {k: {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for k, p in INPUTS.items()},
           'results': {k: level_sd(p) for k, p in INPUTS.items()}}
    assert all(r['n_sessions'] > 2 for r in out['results'].values())
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
    print(json.dumps(out['results'], indent=1))
