# フライングの直後（何日以内）の選手は、オッズの見立てより来ないか／2連単のズレから外すと
import json, sys, glob, datetime
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kfile
ROOT = Path(__file__).resolve().parent
FDAY = defaultdict(list)
for p in sorted(glob.glob(str(ROOT / 'official' / 'K' / 'K*.txt'))):
    d = '20' + Path(p).stem[1:]
    for r in kfile.load(p):
        for b in r['boats'].values():
            if b['F']: FDAY[b['toban']].append(d)
dt = lambda s: datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
A = ('A1', 'A2')
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def stake(B, a, b, g, eo):
    if g >= 3: return 1
    has = any(bad(B, x) for x in B)
    byA = (3 if g >= 2 else 2) if has and not bad(B, a) and not bad(B, b) else 1
    byG = 3 if g >= 2 else (2 if g >= 1.7 else 1)
    return min(3, max(byA, byG) + 1) if eo <= 50 else 1
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    C = defaultdict(lambda: [0, 0.0, 0, 0.0, 0]); P = defaultdict(lambda: [0, 0])
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        today = dt(f.stem)
        for r in json.loads(f.read_text())['races']:
            if not r.get('t') or not r.get('ex') or not r.get('b'): continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            if not w: continue
            def days(b):
                ds = [(today - dt(x)).days for x in FDAY.get(r['t'].get(b), []) if dt(x) < today]
                return min(ds) if ds else None
            lab = lambda b: (lambda d: 'F後7日以内' if d is not None and d <= 7 else 'F後8〜30日' if d is not None and d <= 30 else 'それ以外')(days(b))
            s = sum(1 / o for o in ex.values()); win = defaultdict(float); t2 = defaultdict(float)
            for k, o in ex.items(): win[k[0]] += 1 / o / s; t2[k[0]] += 1 / o / s; t2[k[2]] += 1 / o / s
            for b in B:
                c = C[lab(b)]; c[0] += 1; c[1] += win.get(b, 0); c[2] += w[0][0] == b; c[3] += t2.get(b, 0); c[4] += b in (w[0][0], w[0][2])
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [tri.get(f'{a}-{b}-{y}') for y in '123456' if y not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if g < 1.5 or a == '6' or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w[0] == pair else 0; u = stake(B, a, b, g, eo)
                fa = lab(a) != 'それ以外'; f7 = lab(a) == 'F後7日以内'; f2 = lab(b) == 'F後7日以内'
                for k, uu in [('今のまま', u), ('頭がF後30日以内なら外す', 0 if fa else u), ('頭がF後7日以内なら外す', 0 if f7 else u), ('1・2着にF後7日以内がいたら外す', 0 if f7 or f2 else u)]:
                    if uu: P[k][0] += 100 * uu; P[k][1] += p * uu
    print(name)
    for k, (n, pw, aw, p2, a2) in sorted(C.items()):
        print(f'  {k}: {n}艇 1着 {aw/max(pw,1e-9):.2f}  2着内 {a2/max(p2,1e-9):.2f}（実際÷見立て）')
    for k, (c, bk) in P.items(): print(f'  [2連単] {k}: 利益{bk-c:+,}円')
