import json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, '/home/claude/root-score/ogr-data')
import kfile
OG = '/home/claude/root-score/ogr-data/'
# 46 2号艇の壁：その選手が2号艇のとき、3・4号艇が1着になった割合（過去、Kから）
WALL = defaultdict(lambda: [0, 0]); WK = {}
import bisect
for f in sorted(Path(OG + 'official/K').glob('K2[3456]*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        if '2' not in r['boats']: continue
        t = r['boats']['2']['toban']; w = next((b for b, x in r['boats'].items() if x['pos'] in ('01', '1')), None)
        WK.setdefault(t, []).append((d, w in ('3', '4')))
for t in WK: WK[t].sort()
def wall(t, d):
    v = WK.get(t)
    if not v: return None
    i = bisect.bisect_left([x[0] for x in v], d); xs = [x[1] for x in v[max(0, i - 60):i]]
    return sum(xs) / len(xs) if len(xs) >= 20 else None
G = defaultdict(lambda: [0, 0.0, 0])
def add(k, imp, hit): a = G[k]; a[0] += 1; a[1] += imp; a[2] += hit
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261210': continue
    bf = Path('before') / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    day = defaultdict(list)
    for r in json.loads(f.read_text())['races']: day[r['j']].append(r)
    for j, rs in day.items():
        rs.sort(key=lambda r: int(r['r'])); prev_big = None
        for r in rs:
            ex, tri, trio, res, T = r.get('ex'), r.get('tri') or {}, r.get('trio') or {}, r.get('res') or {}, r.get('t') or {}
            w3 = res.get('3連単'); rn = int(r['r'])
            if not ex or len([v for v in ex.values() if v]) < 30 or not res.get('2連単'): prev_big = None; continue
            q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
            win = {b: sum(v for k, v in q.items() if k[0] == b) for b in '123456'}
            w1 = res['2連単'][0][0]
            # 37 万舟境界（3連単 90〜99.9倍 と 100〜115倍）
            if len(tri) >= 100 and w3:
                t3 = {k: 1 / v for k, v in tri.items() if v}; s3 = sum(t3.values())
                for k, o in tri.items():
                    if 90 <= o < 100: add('37 3連単 90〜99.9倍', t3[k] / s3, w3[0] == k)
                    elif 100 <= o < 115: add('37 3連単 100〜115倍（万舟）', t3[k] / s3, w3[0] == k)
            for k, o in ex.items():
                if 90 <= o < 100: add('37 2連単 90〜99.9倍', q[k], res['2連単'][0] == k)
                elif 100 <= o < 115: add('37 2連単 100〜115倍', q[k], res['2連単'][0] == k)
            # 39 直前大荒れの反動（同じ場の1つ前のレースが3連単万舟）
            if prev_big is not None:
                tag = '39 前のレースが万舟' if prev_big else '39 前のレースは万舟でない'
                add(tag + '｜1号艇の1着', win['1'], w1 == '1')
                add(tag + '｜穴目（見立て2%未満の2連単）', sum(v for v in q.values() if v < 0.02), q.get(res['2連単'][0], 1) < 0.02)
            prev_big = bool(w3 and w3[1] >= 10000)
            # 40 最終レース
            tag = '40 12R' if rn == 12 else '40 12R以外'
            add(tag + '｜穴目（見立て2%未満の2連単）', sum(v for v in q.values() if v < 0.02), q.get(res['2連単'][0], 1) < 0.02)
            add(tag + '｜1号艇の1着', win['1'], w1 == '1')
            # 46 2号艇の壁
            wl = wall(T.get('2'), d) if T.get('2') else None
            if wl is not None:
                tag = '46 2号艇が壁になる選手（3・4号艇1着が10%未満）' if wl < 0.10 else '46 2号艇が壁にならない（25%以上）' if wl >= 0.25 else None
                if tag:
                    add(tag + '｜3・4号艇の1着', win['3'] + win['4'], w1 in '34')
                    add(tag + '｜1号艇の1着', win['1'], w1 == '1')
            # 49 展示タイムの差
            exv = (BI.get((r['j'], rn)) or {}).get('ex') or {}
            if len(exv) == 6:
                od = sorted(exv, key=exv.get); g12 = exv[od[1]] - exv[od[0]]
                tag = '49 展示1位が2位と0.01秒差以内' if g12 <= 0.01 else '49 展示1位が2位より0.03秒以上速い' if g12 >= 0.03 else None
                if tag: add(tag + '｜展示1位の艇の1着', win[od[0]], w1 == od[0]); add(tag + '｜展示2位の艇の1着', win[od[1]], w1 == od[1])
            # 33 1艇消去：1着見立てが一番低い艇を消して、残り5艇の3連複10通り（1,000円）
            if res.get('3連複'):
                lo = min(win, key=win.get); pay = res['3連複'][1] if lo not in res['3連複'][0].split('=') else 0
                a = G['33 一番人気のない艇を消した3連複10通り（回収率用）']; a[0] += 1; a[1] += 1; a[2] += pay / 1000
json.dump(G, open(sys.argv[1], 'w'), ensure_ascii=False)
