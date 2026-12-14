# ごちゃつくレース（チルト跳ね・進入崩れ）では高いオッズの目が見立てより来るか（12/15 Takuさんの案、締切オッズ 7/10〜12/10）
import json
from pathlib import Path
from collections import defaultdict
import kfile
COURSE = {}
for f in sorted(Path('official/K').glob('K26*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs: COURSE[(d, r['j'], r['r'])] = {b: x['course'] for b, x in r['boats'].items()}
G = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0.0]))   # 点数, 的中, 払戻, 見立て
def band(o): return '1:〜20倍' if o <= 20 else '2:20〜50倍' if o <= 50 else '3:50〜150倍' if o <= 150 else '4:150倍超'
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    bf = Path('before') / f.name
    if not bf.exists(): continue
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']}
    mon = d[4:6]
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        bi = BI.get((r['j'], rn)); C = COURSE.get((d, r['j'], rn))
        if not ex or len(ex) < 30 or not res or not bi or not bi.get('tilt'): continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        tl = bi['tilt']; up = [b for b in '23456' if (tl.get(b) or 0) >= 1.0]
        broken = C is not None and len(C) == 6 and any(C[b] != int(b) for b in C)
        conds = []
        conds.append('チルト+1.0以上の艇がいる' if up else 'チルト跳ねなし')
        if C and len(C) == 6: conds.append('進入が崩れた' if broken else '枠なり')
        for k, o in ex.items():
            hit = res[0] == k; p = res[1] if hit else 0
            for c in conds:
                for tag in (f'{c}｜{band(o)}',):
                    a = G[tag][mon]; a[0] += 1; a[1] += hit; a[2] += p; a[3] += q[k] / s
            for b in up:
                a_, c_ = k.split('-')
                if a_ == b:
                    tag = f'チルト跳ねの艇が頭｜2着が1号艇' if c_ == '1' else f'チルト跳ねの艇が頭｜2着が1号艇以外'
                    for t2 in (tag, tag + '｜' + band(o)):
                        x = G[t2][mon]; x[0] += 1; x[1] += hit; x[2] += p; x[3] += q[k] / s
for k in sorted(G):
    n, h, p, iq = [sum(G[k][m][i] for m in G[k]) for i in range(4)]
    up = sum(1 for m in G[k] if G[k][m][2] >= G[k][m][0] * 100)
    print(f'{k}: {n}点 的中{h}（見立て{iq:.0f}本、{h/iq:.2f}倍） 100円均一 回収{p/n:.0f}% 100%以上の月{up}/{len(G[k])}')
