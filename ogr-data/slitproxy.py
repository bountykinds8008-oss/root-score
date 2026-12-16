# SLITの「荒れる／堅い」をオッズだけで再現する（12/17）。are.js の採点のうち、オッズ（3連単）から決まる部分をそのまま計算し、
# オッズ以外（選手・展示などの点）は一定の値で置く。実際のSLITの記録（slit-data/days）と照らして、その値を決める
import math, json, glob
from pathlib import Path
def clamp(v): return max(0, min(100, v))
def lin(x, x0, x1): return clamp((x - x0) / (x1 - x0) * 100)
def favpts(o):
    x = math.log(o); pts = [(math.log(7), 100), (math.log(10), 97), (math.log(15), 82), (math.log(20), 66), (math.log(40), 25), (math.log(80), 0)]
    if x <= pts[0][0]: return 100
    for i in range(1, len(pts)):
        if x <= pts[i][0]:
            (x0, y0), (x1, y1) = pts[i - 1], pts[i]; return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    return 0
def parts(tri):
    ent = [(k, o) for k, o in tri.items() if o]
    if len(ent) < 60: return None
    tot = sum(1 / o for k, o in ent); p1 = sum(1 / o for k, o in ent if k[0] == '1') / tot
    fav = min(o for k, o in ent); one = [o for k, o in ent if k[0] == '1']; fav1 = min(one) if one else None
    pmk = sum(1 / o for k, o in ent if o >= 80) / tot
    mHead = lin(0.75 - p1, 0, 0.55) * 0.7 + lin(math.log(fav), math.log(4), math.log(40)) * 0.3
    mHimo = lin(math.log(fav1), math.log(5), math.log(30)) if fav1 else 0
    mKata = favpts(fav) * 0.75 + lin(p1, 0.45, 0.78) * 0.25
    return p1, pmk, mHead, mHimo, mKata
def verdict(tri, hR=30, kR=40):
    pp = parts(tri)
    if not pp: return None
    p1, pmk, mHead, mHimo, mKata = pp
    headS = hR * 0.55 + mHead * 0.45; himoS = hR * 0.55 + mHimo * 0.45 * (1 if p1 >= 0.45 else 0.4)
    are = lin(0.932 * pmk, 0.06, 0.38) * 0.75 + max(headS, himoS) * 0.25
    kata = mKata * 0.75 + min(85, kR) * 0.25
    return are > kata
if __name__ == '__main__':
    OG = Path(__file__).resolve().parent
    SL = {}
    for f in glob.glob(str(OG.parent / 'slit-data/days/*.json')):
        x = json.load(open(f))
        for r in x['recs']: SL[(x['hd'], r['k'])] = r['are'] > r['kata']
    D = []
    for f in sorted((OG / 'raw').glob('2026*.json')):
        for r in json.loads(f.read_text())['races']:
            v = SL.get((f.stem, f"{r['j']}-{int(r['r'])}"))
            if v is not None and r.get('tri'): D.append((r['tri'], v))
    best = None
    for hR in range(0, 101, 10):
        for kR in range(0, 101, 10):
            ok = n = 0
            for tri, v in D:
                p = verdict(tri, hR, kR)
                if p is None: continue
                n += 1; ok += p == v
            if not best or ok / n > best[0]: best = (ok / n, hR, kR, n)
    print('一致率 %.3f  hR=%d kR=%d  （%dレース）' % best)
    acc, hR, kR, n = best
    tp = sum(1 for tri, v in D if v and verdict(tri, hR, kR)); fp = sum(1 for tri, v in D if not v and verdict(tri, hR, kR)); pos = sum(1 for tri, v in D if v)
    print('実際の「荒れる」', pos, 'のうち再現できた', tp, '・堅いを荒れると間違えた', fp)
