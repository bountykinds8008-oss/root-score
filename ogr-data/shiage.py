# 仕上げの上手さ・節の途中の仕上がりを市場が見落としていないか（12/15 Takuさんの案）
# 公式成績（K 2024/1〜）で節・今節成績・展示を作り、締切オッズ（raw 7/10〜12/13）の見立てと実際を比べる
import json, re, datetime as dt
from pathlib import Path
from collections import defaultdict
import kfile
# 1) 節ごとの出走記録
RUNS = defaultdict(list)   # (toban) -> [(date, jcd, r, series_id, day_no, top2, ex_rank)]
prev = {}                  # jcd -> (date, title, sid, day)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    txt = f.read_text(encoding='utf-8')
    titles = {m.group(1): m.group(2).replace('　', '').strip() for m in re.finditer(r'^(\d\d)KBGN\n.+?［成績］\s+\S+\s+(.+?)\s+(?:第|最終)', txt, re.M)}
    try: rs = kfile.load(f)
    except Exception: continue
    seen = {}
    for r in rs:
        j = r['j']
        if j not in seen:
            p = prev.get(j); t = titles.get(j, '')
            dd = dt.datetime.strptime(d, '%Y%m%d')
            if p and p[1] == t and (dd - dt.datetime.strptime(p[0], '%Y%m%d')).days == 1: sid, day = p[2], p[3] + 1
            else: sid, day = f'{j}-{d}', 1
            prev[j] = (d, t, sid, day); seen[j] = (sid, day)
        sid, day = seen[j]
        exs = {b: x['ex'] for b, x in r['boats'].items() if x['ex']}
        rank = {b: sorted(exs.values()).index(v) + 1 for b, v in exs.items()} if len(exs) == 6 else {}
        for b, x in r['boats'].items():
            RUNS[x['toban']].append((d, j, r['r'], sid, day, x['pos'].isdigit() and int(x['pos']) <= 2, rank.get(b)))
for t in RUNS: RUNS[t].sort()
# 2) 選手の「後半に伸びる型」：2024/1〜2026/6 の節で、3日目以降の2連対率 − 1〜2日目の2連対率
grow = {}
for t, xs in RUNS.items():
    S = defaultdict(lambda: [[0, 0], [0, 0]])
    for d, j, r, sid, day, top2, rk in xs:
        if d >= '20260701': continue
        h = S[sid][0 if day <= 2 else 1]; h[0] += 1; h[1] += top2
    e = [v for v in S.values() if v[0][0] >= 2 and v[1][0] >= 3]
    if len(e) >= 10:
        a = sum(v[0][1] for v in e) / sum(v[0][0] for v in e); b = sum(v[1][1] for v in e) / sum(v[1][0] for v in e)
        grow[t] = b - a
gv = sorted(grow.values()); hi = gv[int(len(gv) * 0.8)]; lo = gv[int(len(gv) * 0.2)]
print(f'後半伸び型の判定：{len(grow)}人、上位2割は +{hi*100:.1f}pt以上、下位2割は {lo*100:.1f}pt以下')
IDX = {t: {(d, j, r): i for i, (d, j, r, *_rest) in enumerate(xs)} for t, xs in RUNS.items()}
# 3) 締切オッズの期間で、型ごとに見立てと実際
G = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0, 0.0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    mon = d[4:6]
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); B = r.get('b'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単')
        if not ex or len(ex) < 30 or not B or not res or len(T) < 6: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        w1, w2 = res[0].split('-')
        for b in '123456':
            t = T.get(b); i = IDX.get(t, {}).get((d, r['j'], int(r['r'])))
            if i is None: continue
            xs = RUNS[t]; me = xs[i]; sid, day, rk = me[3], me[4], me[6]
            before = [x for x in xs[:i] if x[3] == sid]
            iw = sum(v for k, v in q.items() if k[0] == b); it = sum(v for k, v in q.items() if b in k.split('-'))
            g2 = (B[b].get('g2') or 0) / 100; m2 = B[b].get('m2') or 0; c = B[b]['c']; cls = 'A級' if c in ('A1', 'A2') else 'B級'
            tags = []
            if len(before) >= 3:
                cur = sum(x[5] for x in before) / len(before)
                if cur >= g2 + 0.2: tags.append(f'今節好調（全国2連率より+20pt以上）{cls}')
                elif cur <= g2 - 0.2: tags.append(f'今節不調（全国2連率より−20pt以下）{cls}')
                exr = [x[6] for x in before if x[6]]
                if len(exr) >= 3 and sum(exr) / len(exr) <= 2.5 and 0 < m2 < 30: tags.append('低調機（2連率30%未満）なのに今節の展示が平均2.5位以内')
                if len(exr) >= 3 and sum(exr) / len(exr) >= 4.5 and m2 >= 40: tags.append('好調機（2連率40%以上）なのに今節の展示が平均4.5位以下')
            if day >= 3 and t in grow:
                if grow[t] >= hi: tags.append('後半伸び型の選手（3日目以降）')
                elif grow[t] <= lo: tags.append('後半失速型の選手（3日目以降）')
            if rk and rk <= 2 and 0 < m2 < 30: tags.append('低調機で今日の展示1・2位')
            for k in tags:
                a = G[k][mon]; a[0] += 1; a[1] += iw; a[2] += (w1 == b); a[3] += it; a[4] += (b in (w1, w2))
for k in sorted(G):
    n, iw, w, it, t2 = [sum(G[k][m][i] for m in G[k]) for i in range(5)]
    mw = sum(1 for m in G[k] if G[k][m][1] and G[k][m][2] / G[k][m][1] > 1); mt = sum(1 for m in G[k] if G[k][m][3] and G[k][m][4] / G[k][m][3] > 1)
    print(f"{k}: {n}走 1着 見立て{iw/n*100:.1f}%→実際{w/n*100:.1f}%（{w/iw:.2f}倍、上回った月{mw}/{len(G[k])}） 2着内 見立て{it/n*100:.1f}%→実際{t2/n*100:.1f}%（{t2/it:.2f}倍、上回った月{mt}/{len(G[k])}）")
