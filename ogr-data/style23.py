# 1着は取れないが2・3着に残る選手（コース別）の試験
import json, statistics as st
from pathlib import Path
CS = {k: v for k, v in json.load(open('racers/course.json')).items() if isinstance(v, dict)}
ok = lambda v, c: v['top3'][c] > 0 and v['entry'][c] >= 5
avgw = {c: st.mean([v['win'][c] for v in CS.values() if ok(v, c)]) for c in range(1, 7)}
avg23 = {c: st.mean([v['top3'][c] - v['win'][c] for v in CS.values() if ok(v, c)]) for c in range(1, 7)}
print('コース平均 1着率', {c: round(avgw[c]) for c in avgw}, '2・3着率', {c: round(avg23[c]) for c in avg23})
def typ(t, c):
    v = CS.get(t)
    if not v or not ok(v, c): return None
    w = v['win'][c]; s23 = v['top3'][c] - w
    if w < avgw[c] and s23 > avg23[c] * 1.25: return '23型'
    if w > avgw[c] * 1.25 and s23 < avg23[c]: return '1着型'
    return '普通'
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    S = {}
    def add(k, p): x = S.setdefault(k, [0, 0, 0]); x[0] += 100; x[1] += p; x[2] += p > 0
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r.get('t'): continue
            ex, tri, B, rs, T = r['ex'], r['tri'], r['b'], r['res'], r['t']
            if not all(x in B for x in '123456'): continue
            ty = {b: typ(T.get(b), int(b)) for b in '123456'}
            w2 = rs.get('2連単')
            for pair, eo in ex.items():
                a, bb = pair.split('-'); p = w2[1] if w2 and w2[0] == pair else 0
                if eo <= 50:
                    add('全部（50倍以下）', p)
                    if ty[bb] == '23型': add('全部：2着が23型', p)
                    if ty[a] == '23型': add('全部：頭が23型', p)
                legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                add('買う目 全体', p)
                if ty[bb] == '23型': add('買う目：2着が23型', p)
                if ty[a] == '23型': add('買う目：頭が23型', p)
                if ty[a] == '1着型': add('買う目：頭が1着型', p)
                if ty[bb] == '1着型': add('買う目：2着が1着型', p)
    print(name)
    for k, (c, b, h) in S.items(): print(f'  {k}: {c//100}点 的中{h} 回収率{b/c*100:.0f}%')
