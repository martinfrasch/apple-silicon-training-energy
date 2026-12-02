#!/bin/bash
# Prereg v6 §6: powermetrics in a root restart loop. Each (re)start writes a new numbered file pm_NN.plist in DIR.
# Start once:  sudo screen -dmS pm bash scripts/pm_loop.sh DIR
# Stop (no sudo needed):  touch DIR/STOP_PM      Test a restart (dry run only):  touch DIR/KILL_PM_TEST
D=${1:?usage: pm_loop.sh DIR   (create DIR yourself first, inside your home folder)}
U=${SUDO_USER:-$(id -un)}
H=$(dscl . -read "/Users/$U" NFSHomeDirectory | sed 's/^NFSHomeDirectory: //')   # the invoking user's home, also under sudo
[ -L "${D%/}" ] && { echo "pm_loop.sh: DIR must not be a symbolic link" >&2; exit 1; }
[ -d "$D" ] || { echo "pm_loop.sh: create DIR first (as yourself): mkdir -p $D" >&2; exit 1; }
D=$(cd "$D" && pwd -P) && H=$(cd "$H" && pwd -P) || exit 1   # real paths, links resolved
case "$D/" in "$H"/?*) ;; *) echo "pm_loop.sh: DIR must be inside $H" >&2; exit 1;; esac
n=1
# DIR is the invoking user's own folder, so the STOP_PM / KILL_PM_TEST files need no sudo
while [ ! -e "$D/STOP_PM" ]; do
  while [ -e "$(printf '%s/pm_%02d.plist' "$D" $n)" ]; do n=$((n+1)); done
  f=$(printf '%s/pm_%02d.plist' "$D" $n)
  { [ -L "$f" ] || [ -L "$D/pm_loop.log" ]; } && { echo "pm_loop.sh: symbolic link in DIR, stopping" >&2; exit 1; }   # root must not write through a planted link
  echo "$(date '+%F %T') start $f" >> "$D/pm_loop.log"
  powermetrics -i 100 --samplers cpu_power,gpu_power,ane_power,thermal,tasks -f plist -o "$f" &
  p=$!
  while kill -0 $p 2>/dev/null; do
    [ -e "$D/STOP_PM" ] && kill $p
    if [ -e "$D/KILL_PM_TEST" ]; then rm -f "$D/KILL_PM_TEST"; echo "$(date '+%F %T') test kill" >> "$D/pm_loop.log"; kill $p; fi
    sleep 5
  done
  wait $p; echo "$(date '+%F %T') powermetrics exited rc=$? ($f)" >> "$D/pm_loop.log"
  sleep 5
done
echo "$(date '+%F %T') STOP_PM seen: loop ends" >> "$D/pm_loop.log"
