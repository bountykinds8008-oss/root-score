# 「来ない2艇」を消してからズレを買う案の試験（今のルール全部入り）
import json, io, contextlib
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
LANE = {'1': 0, '2': 0, '3': 0, '4': -5, '5': -10, '6': -15}
def weak2(kind, B, ex, bi, T=None):
    if kind == 'none': return set()
    if kind == 'head1':
        import style23
        return {b for b in '123456' if style23.typ((T or {}).get(b), int(b)) == '1着型'}
    if kind == 'market':   # 2連単の売れ方から見た2着以内の確率が低い2艇
        s = sum(1 / o for o in ex.values()); p = {b: 0 for b in '123456'}
        for k, o in ex.items(): p[k[0]] += 1 / o / s; p[k[2]] += 1 / o / s
    elif kind == 'power':  # 全国2連率＋モーター2連率の半分
        p = {b: (B[b]['g2'] or 0) + (B[b]['m2'] or 0) * 0.5 for b in '123456'}
    elif kind == 'power+lane':
        p = {b: (B[b]['g2'] or 0) + (B[b]['m2'] or 0) * 0.5 + LANE[b] for b in '123456'}
    elif kind == 'power+lane+ex':
        exv = bi.get('ex') or {}
        rk = {b: i for i, b in enumerate(sorted(exv, key=exv.get))} if len(exv) == 6 else {}
        p = {b: (B[b]['g2'] or 0) + (B[b]['m2'] or 0) * 0.5 + LANE[b] - rk.get(b, 2.5) * 2 for b in '123456'}
    return set(sorted(p, key=p.get)[:2])
def run(lo, hi, kind, mode):
    c = b = 0; xc = xb = xh = 0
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
            bi = BI.get((r['j'], r['r'])) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
            rough = (bi.get('wind') or 0) >= 5
            W = weak2(kind, B, ex, bi, r.get('t'))
            w2, wq = rs.get('2連単'), rs.get('2連複')
            Q = {}
            for k, qo in qu.items():
                x, y = k.split('='); e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
                if e1 and e2: Q[frozenset((x, y))] = (qo * (1 / e1 + 1 / e2), qo, k)
            T = []; gx = set()
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                gx.add(frozenset((a, bb)))
                if Q.get(frozenset((a, bb)), (0,))[0] >= 1.5: continue
                u = base(B, a, bb, g, eo)
                if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                cut = (a in W or bb in W) if mode == 'both' else (a in W)
                T.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0), cut=cut))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5 or fs in gx: continue
                u = 2 if g >= 2 else 1
                if rough: u = min(3, u + 1)
                T.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0), cut=bool(set(fs) & W) and mode == 'both'))
            if not T: continue
            T.sort(key=lambda t: -t['g'])
            keep = [t for t in T if not t['cut']][:5]
            for t in [t for t in T if t['cut']]: xc += 100; xb += t['p']; xh += t['p'] > 0
            if keep:
                bg = max(t['g'] for t in keep); low = any((not t['q']) and t['o'] <= 50 for t in keep)
                L = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
                for t in keep:
                    u = min(3, t['u'] + (1 if L >= 4 else 0)); c += 100 * u; b += t['p'] * u
    return c, b, xc, xb, xh
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    print(name)
    for kind, mode in [('none', 'both'), ('head1', 'head'), ('market', 'both'), ('power', 'both'), ('power+lane', 'both'), ('power+lane+ex', 'both'), ('power+lane+ex', 'head')]:
        c, b, xc, xb, xh = run(lo, hi, kind, mode)
        print(f'  {kind}/{mode}: 利益{b-c:+,} 回収率{b/c*100:.1f}%  消した目{xc//100}点 的中{xh} 回収率{xb/max(xc,1)*100:.0f}%')
