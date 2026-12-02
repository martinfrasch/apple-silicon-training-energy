#!/bin/bash
# Prereg v6 supervisor (dry run and main run). Run detached:  screen -dmS v6 bash run_v6.sh OUT PMDIR SESSIONS COLD
# Resumes the runner after a non-zero exit (prereg v5 §4 rule: the rerun session is a lead-in:resume), at most 10 attempts:
#  - before each resume: re-quit listed apps that relaunched (quiet_mac.py --requit), 60 s pause;
#  - the runner gets the newest powermetrics file from PMDIR (pm_loop.sh restarts powermetrics into pm_NN.plist);
#  - watchdog: a runner whose spans.json has not changed for 2400 s is killed and resumed (a session saves at its start,
#    then after the 1500 s cool-down and 60 s baseline at its first gap, so 2400 s is never reached by a healthy run).
set -u
OUT=${1:?OUT}; PMDIR=${2:?PMDIR}; SESSIONS=${3:?SESSIONS}; COLD=${4:-1500}
S=$(cd "$(dirname "$0")" && pwd)
PY=${PYTHON:-python3}
LOG="$OUT/supervisor.log"; mkdir -p "$OUT"; cd "$S" || exit 9
# one supervisor per run folder: a second copy (e.g. one left running after its screen was quit) would start a second runner
L="$OUT/.supervisor.lock"
if ! mkdir "$L" 2>/dev/null; then
  old=$(cat "$L/pid" 2>/dev/null)
  if [ -n "$old" ] && kill -0 "$old" 2>/dev/null; then echo "$(date '+%F %T') REFUSED: supervisor $old is active for $OUT" >> "$LOG"; exit 8; fi
fi
echo $$ > "$L/pid"; trap 'rm -rf "$L"' EXIT
if pgrep -f "warmup_session.py .*--out $OUT" > /dev/null; then echo "$(date '+%F %T') REFUSED: a runner is already active for $OUT" >> "$LOG"; exit 8; fi
note() { echo "$(date '+%F %T') $*" >> "$LOG"; }
newest_growing() {   # newest pm_NN.plist that grows within 120 s, or empty
  for _ in $(seq 24); do
    f=$(ls -t "$PMDIR"/pm_*.plist 2>/dev/null | head -1)
    if [ -n "$f" ]; then a=$(stat -f %z "$f"); sleep 5; [ "$(stat -f %z "$f")" -gt "$a" ] && { echo "$f"; return; }; else sleep 5; fi
  done
}
[ -e "${ENERGY_WORK:-$HOME/energy_work}/quiet_state.json" ] || python3 quiet_mac.py --quit >> "$LOG" 2>&1
for attempt in $(seq 10); do
  [ "$attempt" -gt 1 ] && { python3 quiet_mac.py --requit >> "$LOG" 2>&1; sleep 60; }
  PM=$(newest_growing)
  [ -n "$PM" ] || { note "RUN STOPPED: no growing powermetrics file in $PMDIR"; echo "RUN STOPPED" > "$OUT/STATUS"; exit 2; }
  note "start attempt $attempt (pm $PM)"; echo "running attempt $attempt" > "$OUT/STATUS"
  caffeinate -i "$PY" warmup_session.py --design alt --sessions "$SESSIONS" --k 14 --steps 480 --steps-cnn 2320 \
    --cold "$COLD" --cold-max "$COLD" --min-free-gb 500 --pm-file "$PM" --services-paused --out "$OUT" >> "$OUT/runner.log" 2>&1 &
  rp=$!; t_att=$(date +%s)
  while kill -0 $rp 2>/dev/null; do
    sleep 60
    last=$t_att; [ -e "$OUT/spans.json" ] && { m=$(stat -f %m "$OUT/spans.json"); [ "$m" -gt "$last" ] && last=$m; }
    if [ $(( $(date +%s) - last )) -gt 2400 ]; then   # age since the later of this attempt's start and the last save
      note "WATCHDOG: spans.json unchanged for > 2400 s; killing runner $rp"; kill $rp; sleep 10; kill -9 $rp 2>/dev/null
    fi
  done
  wait $rp; rc=$?; note "runner exit $rc"
  [ $rc -eq 0 ] && { note "RUN COMPLETE"; echo "RUN COMPLETE" > "$OUT/STATUS"; exit 0; }
done
note "RUN STOPPED: 10 attempts used (last rc $rc)"; echo "RUN STOPPED" > "$OUT/STATUS"; exit 1
