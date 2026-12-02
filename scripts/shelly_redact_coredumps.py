"""Make shareable copies of the plug core dumps: same-length masking of network and personal identifiers inside the
memory sections, then recompute each section's crc32 so the dumps still decode. Secrets are read at run time
(plug RPC, macOS names) and never written to this file or printed. Usage: shelly_redact_coredumps.py IN_DIR OUT_DIR PLUG_IP"""
import base64, json, re, subprocess, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import shelly_log as S
IP = sys.argv[3]
ssid = S.get(IP, 'WiFi.GetConfig')['sta']['ssid'].encode()
mac = S.get(IP, 'Shelly.GetDeviceInfo')['mac'].lower()
full = subprocess.run(['id', '-F'], capture_output=True, text=True).stdout.strip()
names = {w.encode() for w in full.split() if len(w) > 2} | {subprocess.run(['scutil', '--get', k], capture_output=True, text=True).stdout.strip().encode() for k in ('ComputerName', 'LocalHostName')}
X = lambda m: b'x' * len(m[0])

def redact(b, found):
    b = bytearray(b)
    def sub(pat, flags=0, fn=X):
        nonlocal b; n = [0]
        def r(m): n[0] += 1; return fn(m)
        b = bytearray(re.sub(pat, r, bytes(b), flags=flags)); found[pat if isinstance(pat, str) else pat[:24]] = found.get(pat[:24] if isinstance(pat, bytes) else pat, 0) + n[0]
    for i in [m.start() for m in re.finditer(re.escape(ssid), b)]:          # Wi-Fi config: SSID, then the passphrase nearby
        w = bytes(b[i + len(ssid): i + len(ssid) + 96]); b[i: i + len(ssid)] = b'x' * len(ssid)
        for m in re.finditer(rb'[!-~]{8,63}', w): b[i + len(ssid) + m.start(): i + len(ssid) + m.end()] = b'x' * (m.end() - m.start())
    found['ssid'] = 1
    sub(re.escape(mac.encode()), re.I); sub(re.escape(bytes.fromhex(mac)))
    sub(re.escape(':'.join(mac[i:i+2] for i in range(0, 12, 2)).encode()), re.I)
    sub(rb'192\.168\.\d{1,3}\.\d{1,3}', fn=lambda m: re.sub(rb'\d', b'x', m[0]))
    sub(re.escape(bytes(map(int, IP.split('.')[:3]))) + rb'[\x00-\xff]', fn=lambda m: b'\x0a\x00\x00' + m[0][3:])
    eui = bytes.fromhex(mac[:6] + 'fffe' + mac[6:]); eui = bytes([eui[0] ^ 2]) + eui[1:]      # IPv6 interface id from MAC
    sub(re.escape(eui)); sub(rb'(?i)(?:[0-9a-f]{1,4}:){2,7}(?::?[0-9a-f]{1,4})+', fn=lambda m: re.sub(rb'[0-9a-fA-F]', b'x', m[0]))
    sub(rb'eyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]*\.?[A-Za-z0-9_-]*')                        # JWT (cloud tokens)
    sub(rb'(?<![0-9a-fA-F])[0-9a-fA-F]{40,}(?![0-9a-fA-F])')                              # hashes / keys
    sub(rb'((?:nonce|cnonce|response|opaque)=")([^"]*)', fn=lambda m: m[1] + b'x' * len(m[2]))
    sub(rb'[ -~]{1,40}(?=\._(?:hap|companion-link|raop|airplay|rdlink|device-info|homekit|sleep-proxy|googlecast|spotify-connect|matter|matterc)\._)')  # mDNS instance names
    sub(rb'[A-Za-z0-9-]{1,30}(?=\xe2\x80\x99s )')                                         # "<Name>'s <device>"
    for n in names: sub(re.escape(n), re.I)
    return bytes(b)

def check(b):
    bad = [re.escape(ssid), re.escape(mac.encode()), re.escape(bytes.fromhex(mac)), rb'192\.168\.\d', rb'eyJhbG'] + [re.escape(n) for n in names]
    return {p[:16]: len(re.findall(p, b, re.I)) for p in bad if re.search(p, b, re.I)}

ind, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(exist_ok=True); tot = {}
for f in sorted(ind.glob('coredump_*_cd*.txt')):
    t = f.read_text(); pre, post = t[:t.find('{')], t[t.rfind('}') + 1:]
    try: d = json.loads(t[t.find('{'): t.rfind('}') + 1])
    except ValueError: print('skip (not complete JSON)', f.name); continue
    for k, v in d.items():
        if isinstance(v, dict) and 'data' in v:
            raw = base64.b64decode(v['data'])
            if zlib.crc32(raw) != v['crc32']: print('skip (crc mismatch: incomplete copy)', f.name, k); break
            r = redact(raw, tot); assert len(r) == len(raw); left = check(r); assert not left, (f.name, k, left)
            v['data'] = base64.b64encode(r).decode(); v['crc32'] = zlib.crc32(r)
    else:
        pass
    if any(isinstance(v, dict) and 'data' in v and zlib.crc32(base64.b64decode(v['data'])) != v['crc32'] for v in d.values()): continue
    meta = json.dumps({k: ({kk: vv for kk, vv in v.items() if kk != 'data'} if isinstance(v, dict) else v) for k, v in d.items()})
    left = check(meta.encode()); assert not left, (f.name, 'json', left)   # base64 text itself can match by chance
    s = json.dumps(d)
    (out / f.name).write_text(pre + s + post)
print('written', len(list(out.glob('*.txt'))), 'files; masked counts by rule:', {k if isinstance(k, str) else k.decode('latin1'): v for k, v in tot.items() if v})
