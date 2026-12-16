# 場の担当記者（公式予想紙の◎○△）を5年分採点する（12/17）
# 使い方：python reporters5.py <キャッシュのフォルダ（hist/comments と fast5_*.pkl と edge は score5 と同じ）>
# 買い方（印から機械的に）：2連単 ◎-○、2連複 ◎=○、3連単 ◎-○-3番手、3連複 ◎○3番手（3番手＝▲、なければ△）。各100円
# 締切オッズがあるレースは 実際÷見込み と、エッジの買い目と並びが同じかどうかも
import sys, gzip, json, pickle, datetime as dt
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent; OG = ROOT.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(OG))
import marks, kpay
S = Path(sys.argv[1]); H = S / 'hist' / 'comments'
OK = {'2連単': 'ex', '2連複': 'qu', '3連単': 'tri'}
def tickets(mk):
    inv = {}
    for b, m in mk.items(): inv.setdefault(m, b)
    a = inv.get('◎'); b = inv.get('○'); c = inv.get('▲') or inv.get('△')
    out = []
    if a and b:
        out += [('2連単', f'{a}-{b}'), ('2連複', '='.join(sorted(a + b)))]
        if c: out += [('3連単', f'{a}-{b}-{c}'), ('3連複', '='.join(sorted(a + b + c)))]
    return out
P = []   # (記者, 日, 場, R, 券種, 目)
for vd in sorted(H.iterdir()):
    v = vd.name
    if v not in marks.VJ: continue
    n = 0
    for f in sorted(vd.glob('*/*.txt.gz')):
        d = f.name[:8]
        try: M = marks.day_marks(v, d, gzip.open(f, 'rt').read())
        except Exception as e: continue
        for (j, r), mk in M.items():
            for typ, c in tickets(mk): P.append((v, d, j, r, typ, c))
        n += len(M)
    print(v, 'レース', n, flush=True)
# 締切オッズとエッジ（fast5）
need = defaultdict(set)
for v, d, j, r, *_ in P: need[d].add((j, r))
sys.path.insert(0, str(OG)); import report2, fan
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
SEX = {}
for f in sorted((OG / 'official/fan').glob('fan*.txt')):
    for r in fan.load(f): SEX[r['toban']] = '女' if r.get('sex') == 2 else '男'
Y = json.load(open(S / 'popyear.json')); RT = {}
for y, dd in Y.items():
    rs = {t: (x[4] + 10) / (x[3] + 10) for t, x in dd.items() if x[0] >= 60}
    for sx in ('男', '女'):
        vv = sorted(q for t, q in rs.items() if SEX.get(t) == sx)
        if vv:
            lo = vv[len(vv) // 5]
            for t, q in rs.items():
                if SEX.get(t) == sx and q <= lo: RT[(y, t)] = 'p'
report2.pop_of = lambda t, d=None: RT.get((str(int(d[:4]) - 1), t)) if d else None
R0 = report2.load_racers(); RACE = {}
for f in sorted(S.glob('fast5_*.pkl')):
    dd = pickle.load(open(f, 'rb'))
    for s in dd['RACES']:
        k = (s['jcd'], int(s['r']))
        if k not in need.get(s['_d'], ()): continue
        ed = {(t['type'], t['combo']): t['stake'] for t in report2.tickets(s, dd['RM'].get(s['_d'][:6], R0), frozenset())[0] if t['type'] != '複勝'}
        RACE[(s['_d'],) + k] = (s.get('odds') or {}, ed)
    del dd; print('fast5', f.name, len(RACE), flush=True)
KP = {}
def res(d, j, r):
    if d not in KP:
        f = OG / 'official/K' / f'K{d[2:]}.txt'; KP[d] = kpay.load(f) if f.exists() else {}
    return KP[d].get((j, r))
NOW = dt.date(2026, 12, 17)
W = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0.0, 0]))   # 記者 → 区分 → [点, 払戻, 当たり, 見込み, 見込みのある点]
E = defaultdict(lambda: [0, 0, 0])   # エッジの買い目 × 記者の◎-○と同じ並びか
for v, d, j, r, typ, c in P:
    R = res(d, j, r)
    if not R or typ not in R: continue
    win, pay = R[typ]; hit = c == win; b = pay if hit else 0
    age = (NOW - dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))).days
    rc = RACE.get((d, j, r)); o = rc and rc[0].get(OK.get(typ, ''), {}).get(c)
    for per in ('全期間', '直近2年', '直近1年'):
        if per == '直近2年' and age > 730: continue
        if per == '直近1年' and age > 365: continue
        for key in (per + '・' + typ, per + '・全部'):
            x = W[v][key]; x[0] += 1; x[1] += b; x[2] += hit
            if o: x[3] += 0.75 / o; x[4] += hit
done = set()
for v, d, j, r, typ, c in P:
    if typ != '2連単' or (v, d, j, r) in done: continue
    done.add((v, d, j, r)); rc = RACE.get((d, j, r)); R = res(d, j, r)
    if not rc or not R: continue
    for (t, k), stake in rc[1].items():
        if t not in ('2連単', '2連複'): continue
        win, pay = R[t]; back = pay * stake // 100 if k == win else 0
        same = (k == c) if t == '2連単' else (set(k.split('=')) == set(c.split('-')))
        tag = f"{v}・{'同じ' if same else '違う'}"
        for tg in (tag, '全員・' + ('同じ' if same else '違う')):
            e = E[tg]; e[0] += 1; e[1] += stake; e[2] += back
out = {}
for v, D in W.items():
    out[v] = {k: {'pts': x[0], 'roi': round(x[1] / x[0], 1), 'hit': round(x[2] / x[0] * 100, 1), 'act_exp': round(x[4] / x[3], 3) if x[3] else None} for k, x in sorted(D.items())}
(ROOT / 'reporters5.json').write_text(json.dumps({'reporters': out, 'edge': {k: {'pts': e[0], 'cost': e[1], 'roi': round(e[2] / e[1] * 100, 1)} for k, e in E.items()}},
                                                ensure_ascii=False, indent=1), encoding='utf-8')
for v, D in out.items():
    print(v, {k: (x['pts'], x['roi'], x['act_exp']) for k, x in D.items() if k.endswith('全部') or '直近2年' in k})
for k, e in sorted(E.items()): print('エッジ', k, e[0], round(e[2] / e[1] * 100, 1))
