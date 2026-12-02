#!/usr/bin/env python3
"""Environment record for every run (reproducibility rule, 2026-11-14): which machine, OS, hardware, power state,
interpreter, every installed package version, the relevant environment variables and the code state.
env_record() returns a JSON-serialisable dict; each run script stores it in its output JSON under meta['environment'].
Self-check: python runenv.py (prints the record)."""
import getpass, hashlib, json, os, platform, socket, subprocess, sys, time
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_KEYS = ('PYTORCH_ENABLE_MPS_FALLBACK', 'PYTORCH_MPS_HIGH_WATERMARK_RATIO', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
            'CUDA_VISIBLE_DEVICES', 'CUBLAS_WORKSPACE_CONFIG', 'PYTHONHASHSEED', 'PYTHONPATH', 'VIRTUAL_ENV',
            'CONDA_DEFAULT_ENV')


def _sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def env_record(extra_paths=()):
    pk = sorted(f'{d.metadata["Name"]}=={d.version}' for d in metadata.distributions() if d.metadata['Name'])
    rec = dict(recorded_at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), host=socket.gethostname(), user=getpass.getuser(),
               os=platform.platform(), machine=platform.machine(), python=sys.version.split()[0],
               executable=sys.executable, cpu_count=os.cpu_count(), argv=sys.argv,
               env={k: os.environ.get(k) for k in ENV_KEYS},
               packages_sha256=hashlib.sha256('\n'.join(pk).encode()).hexdigest(), packages=pk,
               git_hash=_sh('git', '-C', str(ROOT), 'rev-parse', 'HEAD'),
               git_dirty_files=(_sh('git', '-C', str(ROOT), 'status', '--porcelain', 'scripts') or '').splitlines(),
               file_sha256={str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in extra_paths})
    if sys.platform == 'darwin':
        rec.update(macos=platform.mac_ver()[0], chip=_sh('sysctl', '-n', 'machdep.cpu.brand_string'),
                   mem_bytes=_sh('sysctl', '-n', 'hw.memsize'), power=_sh('pmset', '-g', 'batt'),
                   low_power_mode=[l.strip() for l in (_sh('pmset', '-g') or '').splitlines() if 'powermode' in l],
                   thermal=_sh('pmset', '-g', 'therm'), uptime=_sh('uptime'))
    else:
        rec.update(gpu=_sh('nvidia-smi', '--query-gpu=name,driver_version,memory.total,temperature.gpu,power.draw',
                           '--format=csv,noheader'), uptime=_sh('uptime'))
    try:
        import torch
        rec['torch'] = dict(version=torch.__version__, mps=torch.backends.mps.is_available(),
                            cuda=torch.cuda.is_available(), cuda_version=torch.version.cuda,
                            cudnn=torch.backends.cudnn.version() if torch.cuda.is_available() else None,
                            deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
                            num_threads=torch.get_num_threads())
    except ImportError:
        rec['torch'] = None
    return rec


if __name__ == '__main__':
    r = env_record([__file__])
    assert r['packages'] and r['python'] and r['host']
    print(json.dumps({k: v for k, v in r.items() if k != 'packages'}, indent=1)); print(len(r['packages']), 'packages')
