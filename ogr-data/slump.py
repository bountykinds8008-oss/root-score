# Takuさんの案（12/16）：しばらく調子の悪い選手（公表していないけがや病気かもしれない）と、休み明けの選手
# 公式成績（K）だけで、レース日より前の成績から作る（未来の情報は使わない）
#   いつもの力：その日の30日前〜395日前の1年間の、枠ごとの2連対率
#   最近：直近30日の出走で「実際の2連対 − いつもの力から見た2連対の見込み」の平均（8走以上）
#   休み明け：前の出走から60日以上あいて、戻ってから5走以内
# 確かめは 2024/1/30〜2026/7/9 の締切オッズ（2連単）。1着・2着内の 実際÷見立て
# 使い方：python3 slump.py <ogr-history を展開したフォルダ>
import json, gzip, sys, bisect, datetime as dt
from pathlib import Path
from collections import defaultdict
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import kfile
H = Path(sys.argv[1])
P = defaultdict(list)   # 登番 -> [(日付の通し日, 枠, 2連対)]
RACES = []
def dn(d): return (dt.date(int(d[:4]), int(d[4:6]), int(d[6:])) - dt.date(2020, 1, 1)).days
for f in sorted((HERE / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    n = dn(d)
    for r in rs:
        if len(r['boats']) != 6: continue
        for b, x in r['boats'].items(): P[x['toban']].append((n, int(b), x['pos'] in ('01', '02')))
        if d >= '20240130': RACES.append((d, n, r))
for t in P: P[t].sort()
def feat(t, n):
    xs = P.get(t) or []
    i = bisect.bisect_left(xs, (n, 0, False))   # その日より前
    past = xs[:i]
    if not past: return None
    gap = n - past[-1][0]
    # 休み明け：直近の出走の並びを後ろから見て、60日以上のあきがあったか（戻ってから何走目か）
    back = None
    for k in range(len(past) - 1, max(len(past) - 6, 0) - 1, -1):
        if k > 0 and past[k][0] - past[k - 1][0] >= 60: back = len(past) - k; break
    if gap >= 60: back = 0
    base = defaultdict(lambda: [0, 0])
    for m, b, w in past:
        if n - 395 <= m < n - 30: a = base[b]; a[0] += 1; a[1] += w
    tot = sum(a[0] for a in base.values())
    if tot < 40: return ('記録少', back)
    rate = {b: (a[1] + 2) / (a[0] + 4) for b, a in base.items()}
    allr = sum(a[1] for a in base.values()) / tot
    rec = [(b, w) for m, b, w in past if m >= n - 30]
    if len(rec) < 8: return ('最近8走未満', back)
    res = sum(w - rate.get(b, allr) for b, w in rec) / len(rec)
    return (res, back)
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
OD = {}
for d, n, r in RACES:
    if d not in OD:
        OD.clear(); fo = H / 'raw' / d[:4] / f'{d}.json.gz'
        OD[d] = {(x['j'], int(x['r'])): x for x in json.load(gzip.open(fo))['races']} if fo.exists() else {}
    ex = (OD[d].get((r['j'], r['r'])) or {}).get('ex') or {}
    if len([v for v in ex.values() if v]) < 30: continue
    q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
    for b, x in r['boats'].items():
        F = feat(x['toban'], n)
        if F is None: continue
        res, back = F
        e1 = sum(v for k, v in q.items() if k[0] == b); e2 = sum(v for k, v in q.items() if b in k.split('-'))
        w = x['pos'] == '01'; t2 = x['pos'] in ('01', '02')
        grp = '1号艇' if b == '1' else '2〜6号艇'
        if isinstance(res, float):
            k = '1:かなり不調(−0.15以下)' if res <= -0.15 else '2:不調(−0.15〜−0.07)' if res <= -0.07 else '3:ふつう' if res < 0.07 else '4:好調(+0.07〜+0.15)' if res < 0.15 else '5:かなり好調(+0.15以上)'
        else: k = '0:' + res
        for key in (('最近30日の調子（いつもの力との差）', k, grp), ('最近30日の調子（いつもの力との差）', k, d[:4] + ' ' + grp)):
            a = G[key]; a[0] += 1; a[1] += e1; a[2] += w; a[3] += e2; a[4] += t2
        if back is not None:
            bk = '休み明け1走目' if back == 0 else '休み明け2〜5走目'
            a = G[('休み明け（60日以上）', bk, grp)]; a[0] += 1; a[1] += e1; a[2] += w; a[3] += e2; a[4] += t2
for k in sorted(G):
    n_, e1, w, e2, t2 = G[k]
    if n_ < 200: continue
    print(' '.join(k), f'{n_}人 1着 実際÷見立て {w/e1:.2f}（見立て{e1:.0f}）  2着内 {t2/e2:.2f}')
