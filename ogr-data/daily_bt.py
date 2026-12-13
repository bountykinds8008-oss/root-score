# 今のルール（12/13版）を過去の毎日に当てはめる（締切時オッズ）
import json
from pathlib import Path
from oneboost import base, STRONG
ROOT = Path(__file__).resolve().parent
rows = []
for f in sorted((ROOT / 'raw').glob('*.json')):
    BI = {}
    bf = ROOT / 'before' / f.name
    if bf.exists():
        for x in json.loads(bf.read_text())['races']: BI[(x['j'], x['r'])] = x
    c = b = n = h = 0
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex'): continue
        ex, tri, qu, B, res = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
        if not all(x in B for x in '123456'): continue
        bi = BI.get((r['j'], r['r'])) or {}
        exv = bi.get('ex') or {}
        weak = []
        if len(exv) >= 5:
            v = sorted(exv.values()); med = (v[2] + v[3]) / 2 if len(v) == 6 else v[len(v) // 2]
            weak = [k for k in exv if exv[k] >= med + 0.04 and any(any(w in p for w in ('クランク', 'シリンダ', 'キャリボ', 'ピストン')) for p in (bi.get('parts') or {}).get(k, []))]
        best = min(exv, key=exv.get) if len(exv) == 6 else None
        w2, wq = res.get('2連単'), res.get('2連複')
        for pair, eo in ex.items():
            a, bb = pair.split('-')
            legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
            if None in legs or eo > 150: continue
            g = eo * sum(1 / o for o in legs)
            if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2' or a in weak or bb in weak: continue
            u = base(B, a, bb, g, eo)
            if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
            p = w2[1] if w2 and w2[0] == pair else 0
            c += 100 * u; b += p * u; n += 1; h += p > 0
        for k, qo in qu.items():
            x, y = k.split('=')
            e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
            if not e1 or not e2 or qo > 150 or '1' not in (x, y): continue
            if qo * (1 / e1 + 1 / e2) < 1.5: continue
            p = wq[1] if wq and wq[0] == k else 0
            c += 100; b += p; n += 1; h += p > 0
    if c: rows.append((f.stem, n, h, c, b))
tot = 0
for d, n, h, c, b in rows:
    tot += b - c
    print(f'{d[4:6]}/{d[6:]} {n:4d}点 的中{h:3d} 使った{c:7,} 戻り{b:7,} 損益{b-c:+8,} 回収率{b/c*100:6.1f}% 累計{tot:+9,}')
win = sum(1 for r in rows if r[4] > r[3])
print('日数', len(rows), '勝ち日', win, '負け日', len(rows) - win)
