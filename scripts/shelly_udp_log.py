"""Receive the Shelly plug's UDP debug log (Sys.SetConfig debug.udp.addr = "<mac ip>:PORT") and append each datagram,
with the Mac's wall time, to OUT/shelly_udp_<date>.log. Records firmware crash messages around a plug reboot.
Logging only: nothing here feeds the analysis.   Run:  python3 shelly_udp_log.py --plug <plug-ip> --port 5514 --out DIR
Datagrams from any other address are dropped."""
import argparse, socket, time
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=5514); ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--plug', required=True, help="the plug's IP address; other senders are ignored")
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('0.0.0.0', a.port)); s.settimeout(5)   # wake every 5 s to check STOP_UDP
with open(a.out / f'shelly_udp_{time.strftime("%Y-%m-%d_%H%M%S")}.log', 'a', buffering=1) as f:
    while not (a.out / 'STOP_UDP').exists():
        try: data, src = s.recvfrom(65535)
        except socket.timeout: continue
        if src[0] != a.plug: continue
        f.write(f'{time.time():.3f} {src[0]} {data.decode("utf-8", "replace").rstrip()}\n')
