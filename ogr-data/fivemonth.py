# 今のボートエッジのルール（直前情報が要る「風5m・展示1位・大整備」は除く）を、raw の全期間に月ごとに当てはめる
import json, io, contextlib, sys
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
    import style23
USE_BEFORE = '--before' in sys.argv
N = {'01':'桐生','02':'戸田','03':'江戸川','04':'平和島','05':'多摩川','06':'浜名湖','07':'蒲郡','08':'常滑','09':'津','10':'三国','11':'びわこ','12':'住之江','13':'尼崎','14':'鳴門','15':'丸亀','16':'児島','17':'宮島','18':'徳山','19':'下関','20':'若松','21':'芦屋','22':'福岡','23':'唐津','24':'大村'}
M = defaultdict(lambda: [0, 0, 0, 0])        # 月: 使った, 戻り, 勝ち日, 日数
V = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # 場→月: 使った(100円均一), 戻り
L = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # レベル→月
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    mon = f.stem[4:6] + '月'
    bf = Path('before') / f.name
    BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if (USE_BEFORE and bf.exists()) else {}
    dc = db = 0
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('res'): continue
        ex, tri, qu, B, rs, T = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res'], r.get('t') or {}
        if not all(x in B for x in '123456'): continue
        bi = BI.get((r['j'], r['r'])) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
        rough = (bi.get('wind') or 0) >= 5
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
            u = base(B, a, bb, g, eo)
            if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
            if rough: u = min(3, u + 1)
            if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
            Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
        for fs, (g, qo, k) in Q.items():
            if qo > 150 or '1' not in fs or g < 1.5 or fs in gx: continue
            u = 2 if g >= 2 else 1
            if rough: u = min(3, u + 1)
            Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
        if not Tk: continue
        Tk.sort(key=lambda t: -t['g']); Tk = Tk[:5]
        bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
        lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
        for t in Tk:
            u = min(3, t['u'] + (1 if lv >= 4 else 0)); dc += 100 * u; db += t['p'] * u
            x = V[N[r['j']]][mon]; x[0] += 100; x[1] += t['p']
            y = L[lv][mon]; y[0] += 100; y[1] += t['p']
    if dc:
        m = M[mon]; m[0] += dc; m[1] += db; m[2] += db > dc; m[3] += 1
print('月ごと（直前情報' + ('あり' if USE_BEFORE else 'なし') + '）')
tc = tb = 0
for mon, (c, b, w, n) in sorted(M.items()):
    tc += c; tb += b
    print(f'  {mon}: {n}日 使った{c:,} 利益{b-c:+,} 回収率{b/c*100:.0f}% 勝ち日{w}/{n}')
print(f'  合計: 利益{tb-tc:+,} 回収率{tb/tc*100:.0f}%')
print('レベル別（100円均一の回収率、月ごと）')
for lv in sorted(L): print(f'  レベル{lv}: ' + ' '.join(f'{m}{b/c*100:.0f}%' for m, (c, b) in sorted(L[lv].items()) if c))
print('場ごと（100円均一の回収率、月ごと）と、全体を上回った月の数')
mons = sorted(M)
allr = {m: sum(V[v][m][1] for v in V) / max(sum(V[v][m][0] for v in V), 1) for m in mons}
for v in sorted(V, key=lambda v: -sum(V[v][m][1] for m in mons) / max(sum(V[v][m][0] for m in mons), 1)):
    xs = [(m, V[v][m]) for m in mons if V[v][m][0] >= 2000]
    up = sum(1 for m, (c, b) in xs if b / c > allr[m])
    tot = sum(b for _, (c, b) in xs) / max(sum(c for _, (c, b) in xs), 1)
    print(f'  {v}: 全期間{tot*100:.0f}% 全体より上の月 {up}/{len(xs)}  ' + ' '.join(f'{m}{b/c*100:.0f}%' for m, (c, b) in xs))
