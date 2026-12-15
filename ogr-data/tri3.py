import json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, '/home/claude/root-score/ogr-data')
import sim
S = defaultdict(lambda: [0, 0, 0])
def rb(r): return '1:+20〜50%' if r < 1.5 else '2:+50〜100%' if r < 2 else '3:+100〜200%' if r < 3 else '4:+200%以上'
def ob(o): return 'a:〜50倍' if o <= 50 else 'b:50〜150倍' if o <= 150 else 'c:150〜500倍' if o <= 500 else 'd:500倍超'
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    for r in json.loads(f.read_text())['races']:
        ex, qu, tri, trio, res = r.get('ex'), r.get('qu') or {}, r.get('tri'), r.get('trio') or {}, r.get('res') or {}
        if not ex or not tri or not trio or not res.get('3連単'): continue
        w3 = res['3連単']; w3f = res.get('3連複') or ['', 0]
        for t, k, o, g in sim.gaps(ex, qu, tri, trio):
            if t not in ('3連単', '3連複') or g < 1.2: continue
            pay = (w3[1] if w3[0] == k else 0) if t == '3連単' else (w3f[1] if w3f[0] == k else 0)
            for key in (f'{t}｜{rb(g)}', f'{t}｜{rb(g)}｜{ob(o)}'):
                a = S[key]; a[0] += 1; a[1] += pay > 0; a[2] += pay
json.dump(S, open(sys.argv[1], 'w'), ensure_ascii=False)
