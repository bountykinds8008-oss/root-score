import gzip, glob, json, sys, re, pickle
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, '/tmp/claude-0'); sys.path.insert(0, '/home/claude/root-score/ogr-data')
import kfile
from cparse import parse_w
from tone import tone
rows = []; miss = 0; okr = 0
for f in sorted(glob.glob('/tmp/claude-0/hcheck/comments/wakamatsu/*/*.gz')):
    d = Path(f).name[:8]; kf = Path(f'official/K/K{d[2:]}.txt')
    if not kf.exists(): continue
    K = {r['r']: r for r in kfile.load(kf) if r['j'] == '20'}
    races = parse_w(gzip.open(f, 'rt').read())
    for blk in races:
        ts = {b['t'] for b in blk}
        rr = [r for r in K.values() if {x['toban'] for x in r['boats'].values()} == ts]
        if not rr: miss += 1; continue
        r = rr[0]; okr += 1
        lane = {x['toban']: b for b, x in r['boats'].items()}
        for b in blk:
            x = r['boats'][lane[b['t']]]
            sc = tone(b['com'])
            rows.append(dict(d=d, r=r['r'], lane=lane[b['t']], t=b['t'], com=b['com'], ashi=b['ashi'], tone=sc[0], pos=x['pos']))
print('レース対応', okr, '対応できず', miss, '選手コメント', len(rows), 'コメントあり', sum(1 for x in rows if x['com']))
pickle.dump(rows, open('/tmp/claude-0/crows.pkl', 'wb'))
G = defaultdict(lambda: [0, 0, 0])
for x in rows:
    if not x['com']: continue
    k = '強気(+2以上)' if x['tone'] >= 2 else 'やや強気(+1)' if x['tone'] == 1 else 'どちらでもない(0)' if x['tone'] == 0 else '弱気(-1以下)'
    for kk in (k, f"{'1号艇' if x['lane']=='1' else '2〜6号艇'}｜{k}"):
        a = G[kk]; a[0] += 1; a[1] += x['pos'] == '01'; a[2] += x['pos'] in ('01', '02')
for k in sorted(G): n, w, t2 = G[k]; print(f'  {k}: {n}人 1着{w/n*100:.1f}% 2着内{t2/n*100:.1f}%')
