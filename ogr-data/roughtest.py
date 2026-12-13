# 荒れ水面の上乗せを広げる案の試験（今のルール全部入り）
import json, io, contextlib
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
def run(lo, hi, V):
    c = b = 0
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
            exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
            wind, wave = bi.get('wind') or 0, bi.get('wave') or 0
            rough = V['rough'](wind, wave)
            w2, wq = rs.get('2連単'), rs.get('2連複'); T = []
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                u = base(B, a, bb, g, eo)
                if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
                calmhigh = (not rough) and eo > 50
                if rough: u = min(3, u + V.get('rplus', 1) + (V.get('rhigh', 0) if eo > 20 else 0))
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                if calmhigh and V.get('calmflat'): u = 1
                T.append((g, 100 * u, (w2[1] if w2 and w2[0] == pair else 0) * u))
            for k, qo in qu.items():
                x, y = k.split('='); e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
                if not e1 or not e2 or qo > 150 or '1' not in (x, y): continue
                g = qo * (1 / e1 + 1 / e2)
                if g < 1.5: continue
                u = 2 if g >= 2 else 1
                if rough: u = min(3, u + 1)
                T.append((g, 100 * u, (wq[1] if wq and wq[0] == k else 0) * u))
            T.sort(key=lambda t: -t[0])
            for t in T[:5]: c += t[1]; b += t[2]
    return c, b
VS = {
 '今（風5m以上で+100）': dict(rough=lambda w, v: w >= 5),
 '風5m以上か波5cm以上で+100': dict(rough=lambda w, v: w >= 5 or v >= 5),
 '↑＋静か水面の50倍超は100円': dict(rough=lambda w, v: w >= 5 or v >= 5, calmflat=1),
 '↑＋荒れ水面の20倍超はさらに+100': dict(rough=lambda w, v: w >= 5 or v >= 5, calmflat=1, rhigh=1),
 '風4m以上か波4cm以上で+100': dict(rough=lambda w, v: w >= 4 or v >= 4),
 '風6m以上か波6cm以上で+100': dict(rough=lambda w, v: w >= 6 or v >= 6),
}
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    print(name)
    for k, V in VS.items():
        c, b = run(lo, hi, V); print(f'  {k}: 使った{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
