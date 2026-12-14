# 心理のくせの候補：①その場の朝からの流れ ②土日 ③前走1着の選手 ④目ごとの買われ方（12/15 Takuさんの依頼）
import json, datetime as dt
from pathlib import Path
from collections import defaultdict
G = defaultdict(lambda: [0, 0.0, 0])
def add(k, imp, hit): a = G[k]; a[0] += 1; a[1] += imp; a[2] += hit
races = []
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261210': continue
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); res = (r.get('res') or {}).get('2連単')
        if not ex or len([v for v in ex.values() if v]) < 30 or not res: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        races.append((d, r['j'], int(r['r']), q, res[0], r.get('t') or {}))
races.sort()
# ① 流れ
day = defaultdict(list)
for d, j, rn, q, w, T in races: day[(d, j)].append((rn, q, w))
for key, xs in day.items():
    xs.sort()
    for i, (rn, q, w) in enumerate(xs):
        prev = xs[:i]
        if len(prev) < 4: continue
        rate = sum(p[2][0] == '1' for p in prev) / len(prev)
        tag = '1:荒れた日（朝からの1号艇1着率30%以下）' if rate <= 0.3 else '3:固い日（70%以上）' if rate >= 0.7 else '2:ふつうの日'
        i1 = sum(v for k, v in q.items() if k[0] == '1')
        add('①流れ｜' + tag + '｜1号艇の1着', i1, w[0] == '1')
        lo = sum(v for k, v in q.items() if 1 / v / (1 / sum(q.values())) > 0 and k[0] != '1' and v < 0.02)
        add('①流れ｜' + tag + '｜2〜6号艇頭の穴目(見立て2%未満)', lo, w[0] != '1' and q.get(w, 1) < 0.02)
# ② 土日
for d, j, rn, q, w, T in races:
    wd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:])).weekday(); tag = '土日' if wd >= 5 else '平日'
    add('②' + tag + '｜1号艇の1着', sum(v for k, v in q.items() if k[0] == '1'), w[0] == '1')
    add('②' + tag + '｜穴目(見立て2%未満)', sum(v for v in q.values() if v < 0.02), q.get(w, 1) < 0.02)
# ③ 前走1着（同じデータの中で直前に走ったレース）
last = {}
for d, j, rn, q, w, T in races:
    for b, t in T.items():
        if not t: continue
        imp = sum(v for k, v in q.items() if k[0] == b)
        if t in last:
            pd, pw, pimp = last[t]
            if pw: add('③前走1着｜' + ('人気薄で1着（見立て20%未満）' if pimp < 0.2 else '人気で1着'), imp, w[0] == b)
            else: add('③前走1着でない', imp, w[0] == b)
        last[t] = (d, w[0] == b, imp)
# ④ 目ごと
for d, j, rn, q, w, T in races:
    for k, v in q.items(): add('④目｜' + k, v, w == k)
json.dump(G, open('blind2_out.json', 'w'), ensure_ascii=False)
