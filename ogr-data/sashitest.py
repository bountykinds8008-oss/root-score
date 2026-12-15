# 2号艇と3号艇が同じくらいの時（sashi23.py）、2号艇は買われすぎ → 今の買い方に入れたら（12/16）
# 2期間：A 2024/1/30〜2025/6（型は 2021/11〜2023/12 で決める）／B 2025/7〜2026/7/9（型は 2023/7〜2025/6 で決める）
# 買い方は sttest.py の run と同じ（締切オッズ・最大300円。v10.6 の1,000円などは入っていない）
# 使い方：python3 sashitest.py <ogr-history を展開したフォルダ>
import json, io, contextlib, gzip, sys, re
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
    import style23, kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
KR = {}   # (日付, 場, R) -> {艇: (登番, コース, ST)}
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs: KR[(d, r['j'], r['r'])] = {b: (x['toban'], x['course'], x['st'], x['pos']) for b, x in r['boats'].items()}
def types(d0, d1):
    P = defaultdict(lambda: [0, 0, 0, 0])
    for (d, j, rn), B in KR.items():
        if not d0 <= d <= d1: continue
        C = {v[1]: v for v in B.values()}
        if sorted(C) != [1, 2, 3, 4, 5, 6] or any(v[2] is None or v[2] < 0 for v in C.values()): continue
        for c in range(2, 6):
            t, _, st, pos = C[c]; a = P[t]; a[3] += 1
            if st <= C[c - 1][2] - 0.03: a[0] += 1; a[1] += pos == '01'; a[2] += pos in ('04', '05', '06')
    return {t for t, a in P.items() if a[0] >= 15 and a[0] / a[3] >= 0.25 and a[1] / a[0] < 0.10 and a[2] / a[0] >= 0.55}
PER = {'A': ('20240130', '20250630', set()), 'B': ('20250701', '20260709', set())}

DAYS = []
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not any(a <= d <= b for a, b, _ in PER.values()): continue
    bf = H / 'before' / d[:4] / f.name
    BI = {(x['j'], str(x['r'])): x for x in json.load(gzip.open(bf))['races']} if bf.exists() else {}
    DAYS.append((d, json.load(gzip.open(f))['races'], BI))
def run(V=frozenset()):
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        per = 'A' if day <= PER['A'][1] else 'B'; FAIL = PER[per][2]; key = per + ' ' + day[:6]
        for r in races:
            if not r.get('b') or not r.get('ex') or not r.get('res'): continue
            ex, tri, qu, B, rs = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
            if not all(x in B for x in '123456'): continue
            kb = KR.get((day, r['j'], int(r['r']))) or {}
            T = {b: v[0] for b, v in kb.items()}
            bi = BI.get((r['j'], str(r['r']))) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
            rough = (bi.get('wind') or 0) >= 5
            q0 = {k: 1 / v for k, v in ex.items() if v}; s0 = sum(q0.values()) or 1
            w0 = {b: sum(v for k, v in q0.items() if k[0] == b) / s0 for b in '123'}
            near = w0['3'] > 0 and 0.8 <= w0['2'] / w0['3'] <= 1.25   # 2と3が同じくらい
            fl = {'2'} if near else set()
            w2, wq = rs.get('2連単'), rs.get('2連複')
            Q = {}
            for k, qo in qu.items():
                x, y = k.split('='); e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
                if e1 and e2: Q[frozenset((x, y))] = (qo * (1 / e1 + 1 / e2), qo, k)
            Tk = []; gx = set()
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                gx.add(frozenset((a, bb)))
                if Q.get(frozenset((a, bb)), (0,))[0] >= 1.5: continue
                if style23.typ(T.get(a), int(a)) == '1着型': continue
                if 'h' in V and a in fl: continue
                if 's' in V and bb in fl: continue
                u = base(B, a, bb, g, eo)
                if 'p3' in V and near and a == '3': u = min(3, u + 1)
                if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5: continue
                if fs in gx: continue
                if 'q' in V and fs & fl: continue
                u = 2 if g >= 2 else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g']); Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if lv >= 4 else 0))
                M[key][0] += 100 * u; M[key][1] += t['p'] * u
    return M
ALL = run(); mons = sorted(ALL)
def tot(M, p): c = sum(v[0] for k, v in M.items() if k[0] == p); b = sum(v[1] for k, v in M.items() if k[0] == p); return c, b
for p in 'AB':
    c, b = tot(ALL, p); print(f'今の買い方 {p}: 買い{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
for nm, V in (('2と3が同じくらいなら2が頭の2連単を外す', {'h'}), ('同・2が2着の2連単を外す', {'s'}), ('同・2が入る2連複を外す', {'q'}), ('同・3が頭の2連単を+100円', {'p3'}), ('2頭を外す＋3頭+100円', {'h', 'p3'})):
    W = run(frozenset(V)); out = []
    for p in 'AB':
        c, b = tot(ALL, p); wc, wb = tot(W, p); ms = [m for m in mons if m[0] == p]
        pu = sum(1 for m in ms if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0])); pe = sum(1 for m in ms if (W[m][1] - W[m][0]) == (ALL[m][1] - ALL[m][0]))
        out.append(f'{p}: 利益の差{(wb-wc)-(b-c):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-b/c*100:+.1f}） 買う額{wc-c:+,} 利益が増えた月{pu}/{len(ms)}（同じ{pe}）')
    print(nm, '｜', ' ／ '.join(out))
