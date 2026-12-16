# 5年分の残り（作るのに使っていない 2021/12〜2023/5/15）で、アプリ v10.9 と同じ判定（report2.tickets）を締切オッズで回し、
# ルールごとに「無かったら」との差を出す。使い方：python3 validate5.py <hist dir> <D0> <D1>
import json, gzip, sys, io, contextlib, datetime as dt, math, re
from pathlib import Path
from collections import defaultdict
OG = Path('/home/claude/root-score/ogr-data'); sys.path.insert(0, str(OG))
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import report2, kfile
from agefeat import age_at, age_feats
H = Path(sys.argv[1]); D0, D1 = sys.argv[2], sys.argv[3]
# K：登録番号と30日の調子（その日より前だけ）、複勝
KR = {}; HK = defaultdict(list); KALL = []
for f in sorted((OG / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > D1: break
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        KR[(d, r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}; KALL.append((d, r['j'], r['r'], r['boats']))
        for b, x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
src = (OG / 'appmodel.py').read_text(encoding='utf-8'); src = src[src.index('STRONG = ['):src.index('RACES = []')]
ns = {'np': np, 'math': math, 're': re}; exec(src, ns); feats = ns['feats']
E = json.loads((OG / 'racers/edge_age.json').read_text()); W_, MU, SD = (np.array(E[k]) for k in ('w', 'mu', 'sd')); CUT = E.get('cut', 0)
BIRTH = (json.loads((OG / 'racers/form.json').read_text()) or {}).get('birth') or {}
def ratios(s, d):
    B = s['boats']; bi = s['bi']; EX = s['odds']['ex']
    if len([v for v in EX.values() if v]) < 30: return None
    q = {k: 1 / v for k, v in EX.items() if v}; t = sum(q.values())
    pm = np.array([sum(v for k, v in q.items() if k[0] == b) / t for b in '123456'])
    X = feats(pm, B, lambda b: form(B[b].get('t'), d), bi.get('ex') or {}, bi.get('tilt') or {}, bi.get('st') or {}, bi.get('parts') or {}, bi.get('wind'), s['jcd'], int(s['r']))
    A = [[float(v) for v in age_feats(b, B[b].get('c'), age_at(BIRTH.get(B[b].get('t') or ''), d))] for b in '123456']
    X = np.hstack([X, np.array(A)])
    sc = ((X - MU) / SD) @ W_; sc -= sc.max(); p = np.exp(sc); p /= p.sum()
    return {b: float(p[i] / pm[i]) for i, b in enumerate('123456')}

ERA = len(sys.argv) > 4 and sys.argv[4] == 'era'
import statistics as stt
def stv(x):
    if not x: return None
    x = str(x).strip(); dg = re.sub(r'[^\d]', '', x)
    if not dg: return None
    v = float('0.' + dg[-2:]); return -v if x.startswith('F') else v
BEX = {}   # (d,j,r,b) -> 展示ST
def build_lists(m0):
    """その月の初日より前の365日のKと直前情報だけで、formjson.py・style23 と同じ作り方のリストを作る"""
    d1 = m0; d0 = (dt.datetime.strptime(m0, '%Y%m%d') - dt.timedelta(days=365)).strftime('%Y%m%d')
    d400 = (dt.datetime.strptime(m0, '%Y%m%d') - dt.timedelta(days=400)).strftime('%Y%m%d')
    E = defaultdict(list); HS = defaultdict(list); SH = defaultdict(list); C = defaultdict(lambda: [[0]*7, [0]*7, [0]*7])
    for d, j, rn, boats in KALL:
        if d >= d1: break
        if d < d400: continue
        ex = {b: x['ex'] for b, x in boats.items() if x['ex']}
        rk = {b: i + 1 for i, b in enumerate(sorted(ex, key=ex.get))} if len(ex) == 6 else None
        for b, x in boats.items():
            t = x['toban']; pos = int(x['pos']) if x['pos'].isdigit() else 6
            if rk: E[t].append(pos - rk[b])
            if x['st'] is not None and not x['F'] and x['st'] > 0: SH[t].append((x['course'], x['st']))
            if x['st'] is not None and not x['F']:
                e = BEX.get((d, j, int(rn), b))
                if e is not None and e > 0: HS[t].append(x['st'] - e)
            c = x.get('course')
            if d >= d0 and c and 1 <= c <= 6:
                v = C[t]; v[0][c] += 1; v[1][c] += pos == 1; v[2][c] += pos <= 3
    ban = {t for t, xs in E.items() if len(xs[-30:]) >= 12 and sum(xs[-30:]) / len(xs[-30:]) >= 0.8}
    MS = {t: stt.mean(v[-20:]) for t, v in HS.items() if len(v) >= 8}; hikae, fumi = set(), set()
    if len(MS) > 30:
        vs = sorted(MS.values()); q0, q1 = vs[len(vs) // 3], vs[2 * len(vs) // 3]
        fumi = {t for t, m in MS.items() if m <= q0}; hikae = {t for t, m in MS.items() if m >= q1}
    stp = {}
    for t, xs in SH.items():
        ok = [v for c, v in xs][-60:]
        if len(ok) < 15: continue
        sl = [v for c, v in xs if c <= 3][-40:]; da = [v for c, v in xs if c >= 4][-40:]
        stp[t] = [stt.mean(ok), stt.mean(sl) if len(sl) >= 8 else None, stt.mean(da) if len(da) >= 8 else None]
    CS = {}
    for t, (n, w, t3) in C.items():
        N = sum(n)
        if N < 20: continue
        CS[t] = {'entry': [n[c] / N * 100 for c in range(7)], 'win': [w[c] / n[c] * 100 if n[c] else 0 for c in range(7)], 'top3': [t3[c] / n[c] * 100 if n[c] else 0 for c in range(7)]}
    ok = lambda v, c: v['top3'][c] > 0 and v['entry'][c] >= 5
    T1 = {}
    for c in range(1, 7):
        vs = [v for v in CS.values() if ok(v, c)]
        if not vs: continue
        aw = stt.mean(v['win'][c] for v in vs); a23 = stt.mean(v['top3'][c] - v['win'][c] for v in vs)
        for t, v in CS.items():
            if ok(v, c) and v['win'][c] > aw * 1.25 and v['top3'][c] - v['win'][c] < a23: T1[t] = T1.get(t, '') + str(c)
    return ban, fumi, hikae, stp, T1
syn = lambda L: 1 / sum(1 / v for v in L)
RACES = []
PRE0 = (dt.datetime.strptime(D0, '%Y%m%d') - dt.timedelta(days=400)).strftime('%Y%m%d')
for bf in sorted(H.glob('before/*/*.json.gz')):
    d = bf.name[:8]
    if not PRE0 <= d < D0: continue
    for x_ in json.load(gzip.open(bf))['races']:
        for b_, v_ in (x_.get('st') or {}).items():
            e_ = stv(v_)
            if e_ is not None: BEX[(d, x_['j'], int(x_['r']), b_)] = e_
for f in sorted(H.glob('raw/*/*.json.gz')):
    d = f.name[:8]
    if not D0 <= d <= D1: continue
    bf = H / 'before' / d[:4] / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.load(gzip.open(bf))['races']} if bf.exists() else {}
    for (j_, r_), x_ in BI.items():
        for b_, v_ in (x_.get('st') or {}).items():
            e_ = stv(v_)
            if e_ is not None: BEX[(d, j_, r_, b_)] = e_
    for r in json.load(gzip.open(f))['races']:
        ex, qu, tri, B, res = r.get('ex') or {}, r.get('qu') or {}, r.get('tri') or {}, r.get('b') or {}, r.get('res') or {}
        if not ex or not res or not all(b in B for b in '123456'): continue
        T = KR.get((d, r['j'], int(r['r']))) or {}
        boats = {b: dict(B[b], t=T.get(b)) for b in '123456'}
        w2, wq = res.get('2連単') or ['', 0], res.get('2連複') or ['', 0]
        bets = []
        for k, o in ex.items():
            a, c = k.split('-'); L = [tri.get(f'{a}-{c}-{x}') for x in '123456' if x not in (a, c)]
            if o and all(L):
                g = o / syn(L)
                if g >= 1.15: bets.append({'t': '2連単', 'k': k, 'o': o, 'r': round(g, 3), 'pay': w2[1] if w2[0] == k else 0})
        for k, o in qu.items():
            a, c = k.split('='); L = [ex.get(f'{a}-{c}'), ex.get(f'{c}-{a}')]
            if o and all(L):
                g = o / syn(L)
                if g >= 1.15: bets.append({'t': '2連複', 'k': k, 'o': o, 'r': round(g, 3), 'pay': wq[1] if wq[0] == k else 0})
        s = {'jcd': r['j'], 'r': int(r['r']), 'boats': boats, 'bi': BI.get((r['j'], int(r['r']))) or {}, 'odds': {'ex': ex, 'qu': qu, 'tri': tri},
             'bets': bets, 'res': res, 'title': ''}
        s['_er'] = ratios(s, d); s['_d'] = d
        RACES.append(s)
print('races', len(RACES), 'days', len({s['_d'] for s in RACES}), 'with before', sum(1 for s in RACES if s['bi']), flush=True)
CUR = {}
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
R = report2.load_racers()
RM = {m: build_lists(m + '01') for m in sorted({s_['_d'][:6] for s_ in RACES})} if ERA else {}
if ERA: print('era lists', {m: tuple(len(x) for x in v) for m, v in list(RM.items())[:3]}, flush=True)
def run(off=frozenset(), flat=False):
    M = defaultdict(lambda: [0, 0]); L = defaultdict(lambda: [0, 0, 0, 0])
    for s in RACES:
        ts, lv = report2.tickets(s, RM.get(s['_d'][:6], R), off)
        for t in ts:
            if t['type'] == '複勝': continue
            st = 100 if flat else t['stake']; p = t['pay'] * st // 100
            M[s['_d'][:6]][0] += st; M[s['_d'][:6]][1] += p
            x = L[lv]; x[0] += 1; x[1] += t['pay'] > 0; x[2] += 100; x[3] += t['pay']
    return M, L
def tot(M): c = sum(v[0] for v in M.values()); b = sum(v[1] for v in M.values()); return c, b
# 12/16夜：「5期間の合計で1円でも利益が増えるなら変える」。今のアプリ（v10.11）を土台に、変える候補を全部入れた形と、その中で1つずつ戻した形を比べる
src = (OG / 'report2.py').read_text(encoding='utf-8')
rep = [("(a == '6' or (B.get(a) or {}).get('c') == 'B2' or (c == '1' and V10 < 10))",
        "((a == '6' and 'h6' not in off) or ((B.get(a) or {}).get('c') == 'B2' and 'hb2' not in off) or (c == '1' and V10 < 10))"),
       ("hot = [g for g in G if (g['type'] == '2連単' and g['ratio'] >= 1.5 and g['odds'] <= 150 and not g['out'])",
        "hot = [g for g in G if (g['type'] == '2連単' and g['ratio'] >= 1.5 and g['odds'] <= (300 if 'o300' in off else 150) and not g['out'])"),
       ("    if '計算で頭の見立てが下がる頭を外す' not in off:\n        er, cut", "    for fn in EXTRA: fn(s, G, off)\n    if '計算で頭の見立てが下がる頭を外す' not in off:\n        er, cut")]
for a_, b_ in rep:
    assert src.count(a_) == 1, a_[:40]; src = src.replace(a_, b_)
exec(compile(src, 'report2x', 'exec'), report2.__dict__)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
FD = defaultdict(list)
for d, j, rn, boats in KALL:
    for b, x in boats.items():
        if x['F']: FD[x['toban']].append(d)
def fmoch(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=120)).strftime('%Y%m%d')
    return any(d0 <= x < d for x in FD.get(t, []))
def x_extra(s, G, off):
    B = s['boats']; d = s['_d']
    for g in G:
        if g['out']: continue
        if 'noOmura' in off and s['jcd'] == '24': g['out'] = 'omura'; continue
        if g['type'] == '2連単':
            a = g['combo'][0]; ta = B[a].get('t')
            if 'xF' in off and a in '456' and ta and fmoch(ta, d): g['out'] = 'F'
report2.EXTRA = [x_extra]
def run9(off):
    M = defaultdict(lambda: [0, 0])
    for s in RACES:
        ts, lv = report2.tickets(s, RM.get(s['_d'][:6], R), off)
        for t in ts:
            if t['type'] == '複勝': continue
            M[s['_d'][:6]][0] += t['stake']; M[s['_d'][:6]][1] += t['pay'] * t['stake'] // 100
    c = sum(v[0] for v in M.values()); b = sum(v[1] for v in M.values()); return c, b
# 変える候補（off に入れると「変えた」状態）
CH = ['1レース最大5点', '矛盾したズレを外す', 'スタートの遅い外枠の頭を外す', '控える型と踏み込む型を外す', '大整備で展示が悪い艇を外す',
      'ナイター7R以降の上乗せ', 'ズレ+100%の400円', 'h6', 'hb2', 'o300', 'xF', 'noOmura']
KEEP = [r for r in report2.RULES if r not in CH and r != '蒲郡特選の5号艇複勝']
import os
if os.environ.get('FINAL'):
    c0, b0 = run9(frozenset()); F = frozenset(os.environ['FINAL'].split('|')); c1, b1 = run9(F)
    print(f'FINAL 今 利益{b0-c0:+,} 回収率{b0/c0*100:.1f}% 買い{c0:,} → 変更後 利益{b1-c1:+,} 回収率{b1/c1*100:.1f}% 買い{c1:,} 差{(b1-c1)-(b0-c0):+,}'); sys.exit()
c0, b0 = run9(frozenset()); print(f'今のアプリ v10.11: 利益{b0-c0:+,} 回収率{b0/c0*100:.1f}% 買い{c0:,}', flush=True)
ALL = frozenset(CH); c1, b1 = run9(ALL); print(f'候補を全部変えた: 利益{b1-c1:+,}（差{(b1-c1)-(b0-c0):+,}） 回収率{b1/c1*100:.1f}% 買い{c1:,}', flush=True)
for k in CH:   # 全部変えた形から1つだけ戻す → 変えたことで増えた利益
    c, b = run9(ALL - {k}); print(f'  CH {k}: {(b1-c1)-(b-c):+,}', flush=True)
for k in KEEP:   # 残すルールも、全部変えた形の上で外してみる
    c, b = run9(ALL | {k}); print(f'  KEEP {k}: {(b1-c1)-(b-c):+,}', flush=True)
