# 隣同士のスタートの組み合わせ：その艇の平均STと、すぐ内側の艇の平均STの差（そのレースより前の最大30走）
import json, io, contextlib, statistics as stt
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import stvar
def avg(t, d):
    xs = [v for dd, v in stvar.H.get(t, []) if dd < d][-30:]
    return stt.mean(xs) if len(xs) >= 12 else None
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    h = '11月' if f.stem < '20261201' else '12月(1〜10日)'
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
        if not all(x in B for x in '123456'): continue
        s = sum(1 / o for o in ex.values())
        A = {b: avg(T.get(b), f.stem) for b in '123456'}
        for b in '23456':
            me, inn = A[b], A[str(int(b) - 1)]
            if me is None or inn is None: continue
            d = inn - me   # プラス＝自分の方が速い
            k = '内側より0.03以上速い' if d >= 0.03 else '内側より0.03以上遅い' if d <= -0.03 else None
            if not k: continue
            k += '・2〜3号艇' if b in '23' else '・4〜6号艇'
            x = S[h][k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s; x[1] += w2[0][0] == b; x[2] += 1
            for pair, eo in ex.items():
                if pair[0] != b: continue
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
for h, D in S.items():
    print(h)
    for k, (mk, w, n, c, bk) in sorted(D.items()):
        print(f'  {k}: {n}艇 1着 実際÷見立て {w/mk:.2f}' + (f' ／ 頭のズレ目 {c//100}点 回収率{bk/c*100:.0f}%' if c else ''))
