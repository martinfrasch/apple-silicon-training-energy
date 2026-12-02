#!/usr/bin/env python3
"""Quit and later restore background apps around energy measurement sessions (author-approved 2026-11-15).
  --check    list which of the apps are running and the CPU share of every root backup/security daemon (no change)
  --quit     quit the running apps (AppleScript 'quit'), record them in STATE, and verify they are gone
  --restore  reopen exactly the apps recorded in STATE, then remove STATE
Root daemons (IDrive engine, Acronis services) are not touched: stopping them needs sudo and Acronis Active
Protection is security software, so that stays the author's decision. Residual activity is measured instead with the
powermetrics 'tasks' sampler.
Usage: python3 scripts/quiet_mac.py --check | --quit | --restore | --requit
"""
import argparse, json, subprocess, sys, time
from pathlib import Path
import os
WORK = Path(os.environ.get('ENERGY_WORK', Path.home() / 'energy_work'))   # run and data folder

APPS = ['Dropbox', 'Google Drive', 'OneDrive', 'Microsoft Teams', 'IDrive', 'Acronis True Image',
        'Mail', 'Messages', 'Safari', 'Google Chrome', 'Slack', 'Calendar', 'News', 'Music']   # example: the study machine's incoming-data apps; edit the list for yours
STATE = WORK / 'quiet_state.json'
GATED_PAT = ('IDriveDaemon', 'Acronis', 'acroprld', 'cyber-protect', 'active_protection', 'escyberprotect')   # prereg v5 §5 gate
DAEMON_PAT = GATED_PAT + ('mds', 'bird', 'cloudd')   # bird/cloudd: iCloud Drive sync (no app to quit; reported by --check)


def running(app):
    r = subprocess.run(['osascript', '-e', f'application "{app}" is running'], capture_output=True, text=True)
    return r.stdout.strip() == 'true'


def daemons(pat=DAEMON_PAT):
    ps = subprocess.run(['ps', '-axo', 'user=,%cpu=,command='], capture_output=True, text=True, errors='replace').stdout.splitlines()
    return [l.strip()[:160] for l in ps if any(p in l for p in pat) and 'quiet_mac' not in l]


def spotlight_on(vol='/System/Volumes/Data'):
    """True unless `mdutil -s` reports indexing disabled on the data volume (prereg v5 §5)."""
    out = subprocess.run(['mdutil', '-s', vol], capture_output=True, text=True).stdout
    return 'Indexing disabled' not in out


def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    for f in ('--check', '--quit', '--restore', '--requit'):
        g.add_argument(f, action='store_true')
    a = ap.parse_args()
    if a.check:
        print(json.dumps({app: running(app) for app in APPS}, indent=1)); print('\n'.join(daemons())); print('gated (v5):', daemons(GATED_PAT) or 'none', '| spotlight on:', spotlight_on()); return
    if a.requit:   # before a resume (prereg v6 §6): quit listed apps that relaunched; the record of what to reopen is kept
        back = [app for app in APPS if running(app)]
        for app in back:
            subprocess.run(['osascript', '-e', f'tell application "{app}" to quit'], capture_output=True)
        time.sleep(10 if back else 0); left = [app for app in back if running(app)]
        print('requit:', back, '| still running:', left); sys.exit(1 if left else 0)
    if a.quit:
        if STATE.exists():
            sys.exit(f'{STATE} exists: restore first (refusing to overwrite the record of what to reopen)')
        was = [app for app in APPS if running(app)]
        STATE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(dict(quit=was, at=time.time()))); tmp.replace(STATE)
        for app in was:
            subprocess.run(['osascript', '-e', f'tell application "{app}" to quit'], capture_output=True)
        time.sleep(10)
        left = [app for app in was if running(app)]
        print('quit:', was, '| still running:', left)
        sys.exit(1 if left else 0)
    if a.restore:
        if not STATE.exists():
            sys.exit('no quiet state recorded; nothing to restore')
        for app in json.loads(STATE.read_text())['quit']:
            subprocess.run(['open', '-g', '-a', app])
        STATE.unlink(); print('restored')


if __name__ == '__main__':
    main()
