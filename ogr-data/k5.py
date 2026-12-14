# 5年分（2021/11〜）の公式成績から、艇ごとの「買う前に分かる情報」と単勝・複勝の払戻を作る（12/15 Takuさんの依頼：ズレ以外で5年通して効くくせを探す）
# 出力：k5.pkl（リポジトリには入れない）
import re, pickle, datetime as dt
from pathlib import Path
from collections import defaultdict, deque
import kfile
Z = str.maketrans('０１２３４５６７８９', '0123456789')
def payouts(text):
    P = {}; j = None; cur = None
    for l in text.splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m\s+(\S+)\s+風\s+(\S+)\s+(\d+)m\s+波\s+(\d+)cm', l)
        if m and j:
            cur = (j, int(m.group(1))); P[cur] = {'name': m.group(2).replace('　', '').translate(Z), 'sky': m.group(4), 'wind': int(m.group(6)), 'wave': int(m.group(7)), 'tan': {}, 'fuku': {}}
            continue
        if cur is None: continue
        m = re.match(r'^\s+単勝\s+([1-6])\s+(\d+)', l)
        if m: P[cur]['tan'][m.group(1)] = int(m.group(2)); continue
        m = re.match(r'^\s+複勝\s+(.*)$', l)
        if m:
            for b, y in re.findall(r'([1-6])\s+(\d+)', m.group(1)): P[cur]['fuku'][b] = int(y)
    return P
CLASS = {}
for f in sorted(Path('official/fan').glob('fan*.txt')):
    yy, mm = int(f.stem[3:5]), int(f.stem[5:7])
    start = dt.date(2000 + yy, 7, 1) if mm == 4 else dt.date(2001 + yy, 1, 1)
    for l in f.read_text(encoding='utf-8', errors='ignore').splitlines():
        m = re.match(r'^(\d{4})', l); g = re.search(r'(A1|A2|B1|B2)[STHR]\d{6}([12])', l)
        if m and g: CLASS.setdefault(m.group(1), []).append((start, g.group(1), g.group(2)))
for t in CLASS: CLASS[t].sort()
def cls_of(t, d):
    c = None
    for s, k, sx in CLASS.get(t, []):
        if s <= d: c = (k, sx)
    return c or ('?', '?')
PTS = {1: 10, 2: 8, 3: 6, 4: 4, 5: 2, 6: 1}
H = defaultdict(deque); HL = defaultdict(lambda: defaultdict(deque)); MOT = defaultdict(deque)
ROWS = []
for f in sorted(Path('official/K').glob('K*.txt')):
    d = dt.date(2000 + int(f.stem[1:3]), int(f.stem[3:5]), int(f.stem[5:7]))
    if d < dt.date(2021, 11, 1): continue
    text = f.read_text(encoding='utf-8'); P = payouts(text)
    try: rs = kfile.load(f)
    except Exception: continue
    today = []
    for r in rs:
        info = P.get((r['j'], r['r']))
        if not info or not info['tan'] or len(r['boats']) < 6: continue
        exs = {b: x['ex'] for b, x in r['boats'].items() if x['ex']}
        rank = {b: sorted(exs.values()).index(v) + 1 for b, v in exs.items()} if len(exs) == 6 else {}
        best = min(exs.values()) if exs else None
        feats = {}
        for b, x in r['boats'].items():
            t = x['toban']; c, sx = cls_of(t, d)
            h = H[t]
            while h and (d - h[0][0]).days > 180: h.popleft()
            n = len(h); wr = sum(p for _, p, _ in h) / n if n >= 10 else None
            f30 = [k for dd, _, k in h if (d - dd).days <= 30]; form = sum(f30) / len(f30) if len(f30) >= 6 else None
            hl = HL[t][b]
            while hl and (d - hl[0][0]).days > 365: hl.popleft()
            lw = sum(k for _, k in hl) / len(hl) if len(hl) >= 8 else None
            mk = (r['j'], x.get('motor') if 'motor' in x else None)
            feats[b] = dict(t=t, cls=c, sex=sx, wr=wr, form=form, lanewin=lw, ex=x['ex'], exr=rank.get(b), exgap=(x['ex'] - best) if x['ex'] and best else None,
                            course=x['course'], pos=x['pos'])
        sexes = [feats[b]['sex'] for b in feats]
        wrs = sorted([v['wr'] for v in feats.values() if v['wr'] is not None], reverse=True)
        for b, v in feats.items():
            v['wrr'] = (wrs.index(v['wr']) + 1) if v['wr'] is not None else None
        ROWS.append(dict(d=d, j=r['j'], r=r['r'], name=info['name'], wind=info['wind'], wave=info['wave'], sky=info['sky'], tan=info['tan'], fuku=info['fuku'],
                         fem=all(s == '2' for s in sexes), boats=feats))
        today.append(r)
    for r in today:
        for b, x in r['boats'].items():
            pos = int(x['pos']) if x['pos'].isdigit() else 7
            H[x['toban']].append((d, PTS.get(pos, 0), pos <= 2))
            HL[x['toban']][b].append((d, pos == 1))
pickle.dump(ROWS, open('/tmp/claude-0/k5.pkl', 'wb'))
print('レース', len(ROWS), ROWS[0]['d'], ROWS[-1]['d'])
