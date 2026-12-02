"""Reassemble the core dumps the plug sent over UDP after each crash (records 'CD:<n>:<hex seq>:<chunk>')."""
import re, sys, json, time, base64, collections
from pathlib import Path
REC = re.compile(rb'(\S+) (\d+) (\d+\.\d+) (\d) (\d)\|(.*)', re.S)
dumps = collections.defaultdict(dict); first_seen = {}; boot = None; recs = 0
for l in open(sys.argv[1], 'rb'):
    w, _, rest = l.rstrip(b'\n').partition(b' '); _, _, rest = rest.partition(b' ')
    for part in rest.split(b'\x00'):
        m = REC.match(part.strip())
        if not m: continue
        recs += 1; msg = m[6]
        if msg.startswith(b'core_dump_sender'): boot = float(w); print(time.strftime('%m-%d %H:%M:%S', time.localtime(boot)), msg[:120].decode())
        c = re.match(rb'CD:(\d+):([0-9a-f]{4}):(.*)', msg, re.S)
        if c and boot:
            k = (boot, int(c[1])); dumps[k].setdefault(int(c[2], 16), c[3].strip()); first_seen.setdefault(k, float(w))
out = Path(sys.argv[2]); out.mkdir(exist_ok=True); summary = []
for (b, n), ch in sorted(dumps.items()):
    seqs = sorted(ch); body = b''.join(ch[i] for i in seqs)
    txt = body.decode('utf-8', 'replace')
    hdr = txt[txt.find('{'): txt.find('}', txt.find('{')) + 1] if '{' in txt else ''
    tag = time.strftime('%m%d_%H%M%S', time.localtime(b)); f = out / f'coredump_{tag}_cd{n}.txt'; f.write_bytes(body)
    summary.append(dict(boot=time.strftime('%F %T', time.localtime(b)), cd=n, chunks=len(seqs), max_seq=seqs[-1],
                        complete=seqs == list(range(seqs[0], seqs[-1] + 1)), end_marker='END CORE DUMP' in txt, header=hdr[:600], file=f.name))
json.dump(summary, open(out / 'summary.json', 'w'), indent=1); print('records', recs)
for s in summary: print(s['boot'], 'cd', s['cd'], 'chunks', s['chunks'], 'contiguous', s['complete'], 'end', s['end_marker'])
print(summary[0]['header'] if summary else 'none')
