"""Read the plug's UDP debug log: find boots (device uptime drops), and summarise what preceded each one."""
import re, sys, time, collections
L = re.compile(rb'^(\d+\.\d+) (\S+) (\S+) (\d+) (\d+\.\d+) (\d) (\d)\|(\S+)\s+(.*)$')
rows = []
for l in open(sys.argv[1], 'rb'):
    m = L.match(l.rstrip(b'\n'))
    if m: rows.append((float(m[1]), int(m[4]), float(m[5]), int(m[7]), m[8].decode('utf-8', 'replace'), m[9][:300].decode('utf-8', 'replace')))
print('parsed lines', len(rows))
lv = collections.Counter(r[3] for r in rows); print('by level', dict(lv))
errs = collections.Counter((r[3], r[4], re.sub(r'\d+', 'N', r[5])[:110]) for r in rows if r[3] < 2)
print('--- level<2 message types (count):'); [print(c, k) for k, c in errs.most_common(25)]
boots = [i for i in range(1, len(rows)) if rows[i][2] + 5 < rows[i - 1][2]]
print('--- boots', len(boots))
T = lambda w: time.strftime('%m-%d %H:%M:%S', time.localtime(w))
for i in boots:
    p, q = rows[i - 1], rows[i]
    pre = [r for r in rows[:i] if r[0] > p[0] - 120]
    mods = collections.Counter(r[4] for r in pre)
    print(f'{T(p[0])} last line (dev uptime {p[2]:.0f} s, seq {p[1]}) -> first boot line {T(q[0])} (+{q[0]-p[0]:.1f} s, dev uptime {q[2]:.1f})')
    print('   last:', p[4], p[5][:150]); print('   120 s before, modules:', dict(mods.most_common(6)))
    w = [r for r in pre if r[3] < 2]; [print('   lvl', r[3], T(r[0]), r[4], r[5][:140]) for r in w[-4:]]
    b = [r for r in rows[i:i + 40] if re.search(r'reset|reason|boot|rst|panic|core|heap|version|fw', r[5], re.I)]
    [print('   boot:', r[4], r[5][:160]) for r in b[:6]]
