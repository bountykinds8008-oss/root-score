# インもアウトも：インが来るか分からないレースで、イン（1号艇頭）の「来たら結構つく」目と、アウトのズレ目を一緒に買う。締切オッズで試す
import json, gzip, sys, itertools
from pathlib import Path
from collections import defaultdict
H = Path(sys.argv[1]); D0, D1 = sys.argv[2], sys.argv[3]
syn = lambda L: 1 / sum(1 / v for v in L)
RACES = []
for f in sorted(H.glob('raw/*/*.json.gz')):
    d = f.name[:8]
    if not D0 <= d <= D1: continue
    for r in json.load(gzip.open(f))['races']:
        ex, tri, trio, res = r.get('ex') or {}, r.get('tri') or {}, r.get('trio') or {}, r.get('res') or {}
        if len(ex) < 30 or len(tri) < 100 or not res.get('3連単'): continue
        RACES.append((d, r['j'], ex, tri, trio, res))
print('races', len(RACES), flush=True)
def plan(ex, tri, trio, P):
    q = {k: 1 / v for k, v in ex.items() if v}; z = sum(q.values())
    p1 = sum(v for k, v in q.items() if k[0] == '1') / z
    if not P['lo'] <= p1 <= P['hi']: return None
    t3 = {k: 1 / v for k, v in tri.items() if v}; z3 = sum(t3.values())
    # イン：1号艇頭で「来たら結構つく」目を、来る見込みの高い順に
    cand = []
    for k, o in ex.items():   # 1号艇頭の2連単：ズレ（3連単から見て割安）があって、来たら結構つく目
        a, bb = k.split('-')
        if a != '1' or not o or o < P['in2']: continue
        L = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
        if all(L) and o / syn(L) >= P['gin']: cand.append(('2連単', k, o, o / syn(L)))
    for k, o in trio.items():   # 1号艇を含む3連複：3連単6点より割安で、結構つく目
        if '1' not in k.split('=') or not o or o < P['in3']: continue
        L = [tri.get('-'.join(pp)) for pp in itertools.permutations(k.split('='))]
        if all(L) and o / syn(L) >= P['gin']: cand.append(('3連複', k, o, o / syn(L)))
    cand.sort(key=lambda c: -c[3]); IN = cand[:P['nin']]
    # アウト：1号艇が頭でない2連単のズレ目（3連単から見て割安）と、1号艇を含まない3連複のズレ目
    OUT = []
    for k, o in ex.items():
        a, b = k.split('-')
        if a == '1' or not o or o < P['out2']: continue
        L = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)]
        if all(L) and o / syn(L) >= P['g'] and o <= P['omax']: OUT.append(('2連単', k, o, o / syn(L)))
    for k, o in trio.items():
        if '1' in k.split('=') or not o: continue
        L = [tri.get('-'.join(pp)) for pp in itertools.permutations(k.split('='))]
        if P['q3'] and all(L) and o / syn(L) >= P['g3']: OUT.append(('3連複', k, o, o / syn(L)))
    OUT.sort(key=lambda c: -c[3]); OUT = OUT[:P['nout']]
    if len(IN) < 2 or not OUT: return None
    # 金額：インのどれが来ても、合計の金額くらい戻る（チャラ）。残りをアウトに均等
    T = P['T']; ins = [max(100, round(T / c[2] / 100) * 100) for c in IN]
    rest = T - sum(ins)
    if rest < 100 * len(OUT): return None
    outs = [rest // len(OUT) // 100 * 100] * len(OUT)
    return [(c, s, 'in') for c, s in zip(IN, ins)] + [(c, s, 'out') for c, s in zip(OUT, outs)]
def run(P):
    n = cost = back = 0; inhit = outhit = 0; inpl = []; Y = defaultdict(lambda: [0, 0])
    for d, j, ex, tri, trio, res in RACES:
        pl = plan(ex, tri, trio, P)
        if not pl: continue
        n += 1; c = b = 0; hi = ho = False
        for (t, k, o, _), s, side in pl:
            w = res.get(t)
            c += s
            if w and w[0] == k: b += w[1] * s // 100; hi |= side == 'in'; ho |= side == 'out'
        cost += c; back += b; inhit += hi; outhit += ho; Y[d[:4]][0] += c; Y[d[:4]][1] += b
        if hi: inpl.append(b - c)
    inpl.sort()
    return n, cost, back, inhit, outhit, (inpl[len(inpl) // 2] if inpl else 0), {y: round(v[1] / v[0] * 100, 1) for y, v in sorted(Y.items())}
base = dict(lo=0.30, hi=0.55, in2=6, in3=8, gin=1.2, nin=5, out2=5, g=1.5, omax=150, g3=1.5, q3=1, nout=6, T=3000)
for ch in ({}, dict(g3=2.0), dict(lo=0.2, hi=0.5, g3=2.0), dict(lo=0.2, hi=0.5, g3=2.0, g=1.3), dict(lo=0.2, hi=0.5)):
    P = {**base, **ch}; n, c, b, ih, oh, med, Y = run(P)
    print(f'{ch or "基本"}: {n}レース 買い{c:,} 回収率{b / c * 100:.1f}% 利益{b - c:+,}｜インが来た{ih}（真ん中{med:+,}円）アウト{oh}', flush=True)
