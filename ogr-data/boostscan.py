# 買う目（ズレあり・今のルール）のうち、どんな条件の目が全体より回収率が高いか（2ヶ月とも）
import json, io, contextlib
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
def feats(t, r, B, bi, n):
    a, b = (t['k'].split('-') if not t['q'] else t['k'].split('='))
    exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
    st = bi.get('st') or {}
    f = {
      '2連単': not t['q'], '2連複': t['q'],
      'ズレ+70%以上': t['g'] >= 1.7, 'ズレ+100%以上': t['g'] >= 2,
      '10倍以下': t['o'] <= 10, '10〜30倍': 10 < t['o'] <= 30, '30〜50倍': 30 < t['o'] <= 50, '50倍超': t['o'] > 50,
      '頭1号艇': not t['q'] and a == '1', '頭2号艇': not t['q'] and a == '2', '頭3号艇': not t['q'] and a == '3', '頭4号艇': not t['q'] and a == '4', '頭5号艇': not t['q'] and a == '5',
      '頭A1': not t['q'] and B[a]['c'] == 'A1', '頭A2': not t['q'] and B[a]['c'] == 'A2', '頭B1': not t['q'] and B[a]['c'] == 'B1',
      '2着A級': not t['q'] and B[b]['c'] in ('A1', 'A2'), '2着B級': not t['q'] and B[b]['c'] in ('B1', 'B2'),
      '頭モーター40%以上': not t['q'] and B[a]['m2'] >= 40, '頭モーター30%未満': not t['q'] and 0 < B[a]['m2'] < 30,
      '頭が展示1位': not t['q'] and best == a, '2艇のどちらかが展示1位': best in (a, b),
      '1号艇B1のレース': B['1']['c'] == 'B1', '1号艇A1のレース': B['1']['c'] == 'A1',
      'そのレース1点だけ': n == 1, 'そのレース3点以上': n >= 3,
      '風5m以上': (bi.get('wind') or 0) >= 5, '強い8場': r['j'] in STRONG,
      '1〜6R': r['r'] <= 6, '7〜12R': r['r'] >= 7,
    }
    return [k for k, v in f.items() if v]
res = {}
for name, lo, hi in [('A', '20261110', '20261210'), ('B', '20261010', '20261109')]:
    S = {}; tot = [0, 0]
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        BI = {}
        bf = Path('before') / f.name
        if bf.exists():
            for x in json.loads(bf.read_text())['races']: BI[(x['j'], x['r'])] = x
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, qu, B, rs = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
            if not all(x in B for x in '123456'): continue
            bi = BI.get((r['j'], r['r'])) or {}
            w2, wq = rs.get('2連単'), rs.get('2連複'); T = []
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                T.append(dict(q=0, k=pair, o=eo, g=g, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for k, qo in qu.items():
                x, y = k.split('='); e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
                if not e1 or not e2 or qo > 150 or '1' not in (x, y): continue
                g = qo * (1 / e1 + 1 / e2)
                if g >= 1.5: T.append(dict(q=1, k=k, o=qo, g=g, p=(wq[1] if wq and wq[0] == k else 0)))
            T.sort(key=lambda t: -t['g']); T = T[:5]
            for t in T:
                tot[0] += 100; tot[1] += t['p']
                for k in feats(t, r, B, bi, len(T)):
                    x = S.setdefault(k, [0, 0, 0]); x[0] += 100; x[1] += t['p']; x[2] += t['p'] > 0
    res[name] = (S, tot[1] / tot[0])
SA, ra = res['A']; SB, rb = res['B']
print(f'全体（100円均一）の回収率 11〜12月 {ra*100:.0f}% 10〜11月 {rb*100:.0f}%')
rows = []
for k in SA:
    if k not in SB: continue
    a, b = SA[k], SB[k]
    rows.append((k, a[1] / a[0], b[1] / b[0], a[0] // 100, b[0] // 100, a[2], b[2]))
for k, x, y, na, nb, ha, hb in sorted(rows, key=lambda z: -min(z[1] / ra, z[2] / rb)):
    mark = '◎' if x > ra and y > rb else ''
    print(f'{mark:2}{k}: {x*100:.0f}% / {y*100:.0f}%  （{na}点・的中{ha} / {nb}点・的中{hb}）')
