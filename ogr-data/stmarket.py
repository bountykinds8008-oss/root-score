import json, pickle, sys
from pathlib import Path
from collections import defaultdict
FEAT = pickle.load(open('/tmp/claude-0/stfeat.pkl', 'rb'))
G = defaultdict(lambda: [0, 0.0, 0])
def add(k, imp, hit): a = G[k]; a[0] += 1; a[1] += imp; a[2] += hit
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261210': continue
    bf = Path('before') / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or len([v for v in ex.values() if v]) < 30 or not res: continue
        F = {b: FEAT.get((d, r['j'], rn, b)) for b in '123456'}
        if not all(F.values()): continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        imp = {b: sum(v for k, v in q.items() if k[0] == b) / s for b in '123456'}
        w = res[0][0]; avg = sum(F[b]['pred'] for b in F) / 6
        bi = BI.get((r['j'], rn)) or {}; est = bi.get('st') or {}
        for b in '123456':
            ft = F[b]; grp = '1号艇' if b == '1' else '2・3号艇' if b in '23' else '4〜6号艇'
            dv = ft['pred'] - avg
            add(f'A 予想STがレース平均より｜{grp}｜' + ('1:0.02秒以上早い' if dv <= -0.02 else '3:0.02秒以上遅い' if dv >= 0.02 else '2:ほぼ平均'), imp[b], w == b)
            if b != '1':
                inner = F[str(int(b) - 1)]['pred']; g2 = ft['pred'] - inner
                add(f'B 内側の艇より予想STが｜{b}号艇｜' + ('1:0.03秒以上早い' if g2 <= -0.03 else '3:0.03秒以上遅い' if g2 >= 0.03 else '2:差0.03未満'), imp[b], w == b)
            add(f'C ばらつき｜{grp}｜' + ('1:小さい(0.04未満)' if ft['sd'] < 0.04 else '3:大きい(0.06以上)' if ft['sd'] >= 0.06 else '2:ふつう'), imp[b], w == b)
            add(f'D F持ち｜{grp}｜{ft["F"]}', imp[b], w == b)
            sv = est.get(b)
            if sv and not sv.startswith('F') and sv.replace('.', '').isdigit():
                ev = float(sv); dd = ev - ft['pred']
                add(f'E 展示STが本人の予想より｜{grp}｜' + ('1:0.05秒以上早い' if dd <= -0.05 else '3:0.05秒以上遅い' if dd >= 0.05 else '2:ふつう'), imp[b], w == b)
        # 1号艇の壁：2・3号艇の予想STが1号艇より早い
        g = min(F['2']['pred'], F['3']['pred']) - F['1']['pred']
        add('F 1号艇より2・3号艇が予想STで｜' + ('1:0.03秒以上早い' if g <= -0.03 else '3:0.03秒以上遅い' if g >= 0.03 else '2:差0.03未満'), imp['1'], w == '1')
json.dump(G, open(sys.argv[1], 'w'), ensure_ascii=False)
