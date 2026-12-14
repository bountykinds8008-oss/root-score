# 前づけで進入が崩れたとき、カド（4コース）とその隣の2連単を表裏で買ったら（12/15 Takuさんの案、締切オッズ 7/10〜12/13）ズレ帯別
# 進入は公式成績の本番の進入（展示の進入とほぼ同じとみなす）。前づけ型は blindspot.py と同じ定義
import json
from pathlib import Path
from collections import defaultdict
import kfile
COURSE = {}; MAEZUKE = defaultdict(lambda: [0, 0])
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        COURSE[(d, r['j'], r['r'])] = {b: x['course'] for b, x in r['boats'].items()}
        if d < '20260701':
            for b, x in r['boats'].items():
                if b in '456': a = MAEZUKE[x['toban']]; a[0] += 1; a[1] += x['course'] < int(b)
MZ = {t for t, (n, k) in MAEZUKE.items() if n >= 20 and k / n >= 0.3}
G = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0.0]))   # 点数, 的中, 払戻, 見立て合計
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    mon = d[4:6]
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単')
        C = COURSE.get((d, r['j'], int(r['r'])))
        if not ex or len(ex) < 30 or not res or not C or len(C) < 6: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        at = {c: b for b, c in C.items()}
        if not all(c in at for c in (3, 4, 5)): continue
        waku = all(C[b] == int(b) for b in C)
        kind = '枠なり' if waku else '進入が崩れた'
        pre = '前づけ型が4〜6号艇にいた' if any(T.get(b) in MZ for b in '456') else None
        for nm, (x, y) in (('カドと外隣（4・5コース）', (at[4], at[5])), ('カドと内隣（3・4コース）', (at[3], at[4]))):
            for k in (f'{x}-{y}', f'{y}-{x}'):
                o = ex.get(k)
                if not o: continue
                a_,b_=k.split('-'); legs=[(r.get('tri') or {}).get(f'{a_}-{b_}-{z}') for z in '123456' if z not in (a_,b_)]
                if None in legs: continue
                g=o*sum(1/v for v in legs)
                zb='ズレ+50%以上（今も買う）' if g>=1.5 else 'ズレ+30〜50%（今は買わない）' if g>=1.3 else 'x'
                for tag in [f'{kind}：{nm}：{zb}']:
                    a = G[tag][mon]; a[0] += 1; hit = res[0] == k; a[1] += hit; a[2] += res[1] if hit else 0; a[3] += q[k] / s
for k in sorted(G):
    n, h, p, iq = [sum(G[k][m][i] for m in G[k]) for i in range(4)]
    up = sum(1 for m in G[k] if G[k][m][2] / (G[k][m][0] * 100) >= 1)
    print(f'{k}: {n}点 的中{h}（見立て{iq:.0f}本） 100円均一 回収{p/n:.0f}% 利益{p-n*100:+,}円 回収100%以上の月{up}/{len(G[k])}  ' + ' '.join(f"{m}月{G[k][m][2]/(G[k][m][0]):.0f}%" for m in sorted(G[k])))
