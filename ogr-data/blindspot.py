# 盲点の候補：①展示のあと本番までの風の変化 ②前づけ（進入の変化）を、締切オッズの見立てと比べる（12/15 Takuさんの案）
import json, re
from pathlib import Path
from collections import defaultdict
import kfile
WIND = {}; COURSE = {}; MAEZUKE = defaultdict(lambda: [0, 0])
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]; j = None
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1)
        m = re.match(r'^\s{2,4}(\d{1,2})R\s.*H\d+m.*風\s+\S+\s+(\d+)m', l)
        if m and j: WIND[(d, j, int(m.group(1)))] = int(m.group(2))
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        COURSE[(d, r['j'], r['r'])] = {b: x['course'] for b, x in r['boats'].items()}
        if d < '20260701':
            for b, x in r['boats'].items():
                if b in '456': a = MAEZUKE[x['toban']]; a[0] += 1; a[1] += x['course'] < int(b)
MZ = {t for t, (n, k) in MAEZUKE.items() if n >= 20 and k / n >= 0.3}
print('前づけ型（4〜6号艇のとき3割以上内に入る、2024/1〜2026/6）:', len(MZ), '人')
G = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0, 0, 0]))  # n, imp_win, win, cost, back(1頭5点均一)
def add(tag, mon, iw, win, ret):
    a = G[tag][mon]; a[0] += 1; a[1] += iw; a[2] += win; a[3] += ret[0]; a[4] += ret[1]
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    mon = d[4:6]; bf = Path('before') / f.name
    BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単')
        if not ex or len(ex) < 30 or not res: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); qn = {k: v / s for k, v in q.items()}
        w1 = res[0].split('-')[0]; rn = int(r['r'])
        def imp(b): return sum(v for k, v in qn.items() if k[0] == b)
        def ret(b): return (500, sum(res[1] for k in ex if k[0] == b and k == res[0]))
        bi = BI.get((r['j'], r['r'])) or BI.get((r['j'], rn)) or {}
        wb = bi.get('wind'); wk = WIND.get((d, r['j'], rn))
        if wb is not None and wk is not None:
            ch = wk - wb
            tag = '風が展示より3m以上強まった' if ch >= 3 else '風が展示より3m以上弱まった' if ch <= -3 else '風の変化2m以内'
            add(tag + '：1号艇', mon, imp('1'), w1 == '1', ret('1'))
            for b in '23456': add(tag + '：2〜6号艇', mon, imp(b), w1 == b, ret(b))
        C = COURSE.get((d, r['j'], rn)); mzb = [b for b in '456' if T.get(b) in MZ]
        if mzb:
            add('前づけ型が4〜6号艇にいる：1号艇', mon, imp('1'), w1 == '1', ret('1'))
            for b in mzb: add('前づけ型の本人（4〜6号艇）', mon, imp(b), w1 == b, ret(b))
            for b in '23': add('前づけ型がいるときの2・3号艇', mon, imp(b), w1 == b, ret(b))
            if C and any(C.get(b, 9) < int(b) for b in mzb): add('前づけが実際に起きた：1号艇', mon, imp('1'), w1 == '1', ret('1'))
for k in sorted(G):
    n, iw, w, c, b = [sum(G[k][m][i] for m in G[k]) for i in range(5)]
    mw = sum(1 for m in G[k] if G[k][m][1] and G[k][m][2] / G[k][m][1] > 1)
    print(f'{k}: {n}走 1着 見立て{iw/n*100:.1f}%→実際{w/n*100:.1f}%（{w/iw:.2f}倍、上回った月{mw}/{len(G[k])}） その艇の頭2連単5点均一 回収{b/c*100:.0f}%')
