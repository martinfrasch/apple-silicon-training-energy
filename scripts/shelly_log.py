#!/usr/bin/env python3
"""Shelly Plug (Gen2+ RPC API) logger for the energy instrument study. Written against the documented API before the
device arrived; the on-arrival checks (--check) must pass before it is used in a registered run.
  --check  : device info, 30 s at up to 50 Hz -> achieved poll interval, request latency, how often apower changes,
             clock sync; prints and writes shelly_check.json in --out
  (default): poll Switch.GetStatus at --hz until killed; one JSON line per reading with Mac wall + monotonic stamps taken
             before and after the request, fsynced every 10 lines (a crash loses at most 10 readings)
Device auth (SHA-256 digest, user admin) is supported; the password is read from the macOS Keychain item named by SHELLY_KEYCHAIN_SERVICE (default shelly-plug).
Usage: python3 scripts/shelly_log.py --ip 192.168.x.y [--check] [--hz 5] [--out DIR]
"""
import argparse, hashlib, http.client, json, os, re, secrets, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder


KEYCHAIN_SERVICE = os.environ.get('SHELLY_KEYCHAIN_SERVICE', 'shelly-plug')   # password: `security add-generic-password -a admin -s <service> -w`
_auth = {}                                 # cached digest challenge: realm, nonce, nc


def _password():
    if 'pw' not in _auth:
        r = subprocess.run(['security', 'find-generic-password', '-a', 'admin', '-s', KEYCHAIN_SERVICE, '-w'],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'plug asks for auth but no Keychain item "{KEYCHAIN_SERVICE}" (account admin) was found')
        _auth['pw'] = r.stdout.strip()
    return _auth['pw']


def _digest_header(uri):
    """RFC 7616 digest, SHA-256, qop=auth: the scheme Shelly Gen2+ devices use; urllib only does MD5/SHA-1."""
    h = lambda s: hashlib.sha256(s.encode()).hexdigest()
    _auth['nc'] += 1; nc = f'{_auth["nc"]:08x}'; cnonce = secrets.token_hex(8)
    ha1 = h(f'admin:{_auth["realm"]}:{_password()}'); ha2 = h(f'GET:{uri}')
    resp = h(f'{ha1}:{_auth["nonce"]}:{nc}:{cnonce}:auth:{ha2}')
    return (f'Digest username="admin", realm="{_auth["realm"]}", nonce="{_auth["nonce"]}", uri="{uri}", '
            f'algorithm=SHA-256, qop=auth, nc={nc}, cnonce="{cnonce}", response="{resp}"')


def get(ip, method, timeout=2.0):
    uri = f'/rpc/{method}'
    for attempt in range(2):   # second try only after a fresh 401 challenge (first use, or nonce expired)
        req = urllib.request.Request(f'http://{ip}{uri}')
        if 'nonce' in _auth:
            req.add_header('Authorization', _digest_header(uri))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            ch = e.headers.get('WWW-Authenticate', '')
            if e.code != 401 or attempt or not ch.startswith('Digest'):
                raise
            f = dict(re.findall(r'(\w+)="?([^",]*)"?', ch))
            _auth.update(realm=f['realm'], nonce=f['nonce'], nc=0)


def reading(ip):
    w0, m0 = time.time(), time.monotonic(); s = get(ip, 'Switch.GetStatus?id=0'); w1, m1 = time.time(), time.monotonic()
    return dict(w0=w0, w1=w1, m0=m0, m1=m1, apower=s.get('apower'), voltage=s.get('voltage'), current=s.get('current'),
                pf=s.get('pf'), freq=s.get('freq'), aenergy=s.get('aenergy'), temp=(s.get('temperature') or {}).get('tC'),
                errors=s.get('errors'))


def check(ip, out):
    info = get(ip, 'Shelly.GetDeviceInfo'); t_sys = time.time(); sys_s = get(ip, 'Sys.GetStatus')
    rows, t0 = [], time.monotonic()
    while time.monotonic() - t0 < 30:
        rows.append(reading(ip)); time.sleep(0.02)   # <= 50 Hz: do not hammer the plug
    lat = sorted(r['m1'] - r['m0'] for r in rows); gaps = sorted(b['m0'] - a['m0'] for a, b in zip(rows, rows[1:]))
    ch = [b['m1'] for a, b in zip(rows, rows[1:]) if b['apower'] != a['apower']]
    upd = sorted(b - a for a, b in zip(ch, ch[1:]))
    med = lambda v: v[len(v) // 2] if v else None
    res = dict(device=info, sys=sys_s, n=len(rows), latency_s_median=med(lat), latency_s_max=lat[-1],
               poll_interval_s_median=med(gaps), apower_change_interval_s_median=med(upd), n_apower_changes=len(ch),
               clock_synced=sys_s.get('unixtime') is not None,
               clock_offset_s=(sys_s['unixtime'] - t_sys) if sys_s.get('unixtime') else None, rows=rows)
    (out / 'shelly_check.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ('rows', 'device', 'sys')}, indent=1), info.get('model'), info.get('fw_id'))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ip', required=True); ap.add_argument('--check', action='store_true')
    ap.add_argument('--hz', type=float, default=5.0)
    ap.add_argument('--out', type=Path, default=WORK / 'shelly')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    try:
        if a.check:
            return check(a.ip, a.out)
        path = a.out / f'shelly_{time.strftime("%Y-%m-%d_%H%M%S")}.jsonl'; period = 1.0 / a.hz; nxt = time.monotonic()
        with open(path, 'a') as f:
            for i in range(10 ** 12):
                try:
                    f.write(json.dumps(reading(a.ip)) + '\n')
                except (OSError, http.client.HTTPException) as e:   # URLError, timeouts, connection resets; logged, never silent: a gap shows in the file
                    f.write(json.dumps(dict(w0=time.time(), m0=time.monotonic(), error=repr(e))) + '\n')
                if i % 10 == 9:
                    f.flush(); os.fsync(f.fileno())
                nxt += period; time.sleep(max(0.0, nxt - time.monotonic()))
    except urllib.error.HTTPError as e:
        sys.exit(f'HTTP {e.code} from the plug ({"auth rejected: check the Keychain password" if e.code == 401 else e.reason})')


if __name__ == '__main__':
    main()
