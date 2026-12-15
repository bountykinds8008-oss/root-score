# Takuさんの30テーマのうち未検証分をまとめて：実際÷見立て（締切オッズ）
import json, re, sys, datetime as dt
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, '/home/claude/root-score/ogr-data')
import kfile
OG = '/home/claude/root-score/ogr-data/'
# 選手の支部・期ごとの級（ファン手帳）
CLS = defaultdict(list); BR = {}
for f in sorted(Path(OG + 'official/fan').glob('fan*.txt')):
    yy, mm = int(f.stem[3:5]), int(f.stem[5:7]); st = dt.date(2000 + yy, 7, 1) if mm == 4 else dt.date(2001 + yy, 1, 1)
    for l in f.read_text(encoding='utf-8', errors='ignore').splitlines():
        m = re.match(r'^(\d{4})', l); g = re.search(r'(\S{2})(A1|A2|B1|B2)[STHR]\d{6}[12]', l)
        if m and g: CLS[m.group(1)].append((st, g.group(2))); BR[m.group(1)] = g.group(1)
def prevcls(t, d):
    xs = [c for s, c in sorted(CLS.get(t, [])) if s <= d]
    return (xs[-2] if len(xs) >= 2 else None), (xs[-1] if xs else None)
PREF = {'01': '群馬', '02': '埼玉', '03': '東京', '04': '東京', '05': '東京', '06': '静岡', '07': '愛知', '08': '愛知', '09': '三重', '10': '福井', '11': '滋賀', '12': '大阪', '13': '兵庫', '14': '徳島',
        '15': '香川', '16': '岡山', '17': '広島', '18': '山口', '19': '山口', '20': '福岡', '21': '福岡', '22': '福岡', '23': '佐賀', '24': '長崎'}
# 選手の着順の型（過去1年の1着・2着・3着率）：K から日付順に
HIST = defaultdict(list)
for f in sorted(Path(OG + 'official/K').glob('K2[3456]*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            p = int(x['pos']) if x['pos'].isdigit() else 7
            HIST[x['toban']].append((d, p))
import bisect
DK = {t: [d for d, p in v] for t, v in HIST.items()}
def rates(t, d):
    v = HIST.get(t); 
    if not v: return None
    i = bisect.bisect_left(DK[t], d); j = bisect.bisect_left(DK[t], (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=365)).strftime('%Y%m%d'))
    xs = [p for _, p in v[j:i]]
    if len(xs) < 40: return None
    n = len(xs); return (sum(p == 1 for p in xs) / n, sum(p == 2 for p in xs) / n, sum(p == 3 for p in xs) / n)
G = defaultdict(lambda: [0, 0.0, 0])
def add(k, imp, hit): a = G[k]; a[0] += 1; a[1] += imp; a[2] += hit
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261210': continue
    dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    for r in json.loads(f.read_text())['races']:
        ex, qu, tri, res, B, T = r.get('ex'), r.get('qu') or {}, r.get('tri') or {}, r.get('res') or {}, r.get('b') or {}, r.get('t') or {}
        if not ex or len([v for v in ex.values() if v]) < 30 or not res.get('2連単') or not B: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        w1, w2 = res['2連単'][0].split('-'); w3 = (res.get('3連単') or ['--'])[0].split('-')[-1]
        win = {b: sum(v for k, v in q.items() if k[0] == b) for b in '123456'}; sec = {b: sum(v for k, v in q.items() if k[2] == b) for b in '123456'}
        q3 = {}
        if len(tri) >= 100:
            t3 = {k: 1 / v for k, v in tri.items() if v}; s3 = sum(t3.values()); q3 = {k: v / s3 for k, v in t3.items()}
        third = {b: sum(v for k, v in q3.items() if k[-1] == b) for b in '123456'} if q3 else None
        fav = max(win, key=win.get)
        for b in '123456':
            if b not in B: continue
            t = T.get(b); c = B[b]['c']; rt = rates(t, d) if t else None
            # 9 有名選手：A1で全国勝率7以上
            if c == 'A1' and (B[b].get('gw') or 0) >= 7: add(f'9 A1で勝率7以上（{"1号艇" if b=="1" else "2〜6号艇"}）｜1着', win[b], w1 == b)
            # 13・14 昇級・降級直後
            pc, cc = prevcls(t, dd) if t else (None, None)
            if pc and cc:
                up = pc.startswith('B') and cc.startswith('A'); dn = pc.startswith('A') and cc.startswith('B')
                if up: add('13 昇級直後（B→A）｜1着', win[b], w1 == b)
                if dn: add('14 降級直後（A→B）｜1着', win[b], w1 == b)
            # 16 地元
            if t and BR.get(t) == PREF.get(r['j']): add(f'16 地元選手（{"1号艇" if b=="1" else "2〜6号艇"}）｜1着', win[b], w1 == b)
            # 26・27 2着型・3着型
            if rt:
                r1, r2, r3 = rt
                if r2 >= 0.22 and r1 <= 0.12: add('26 2着型（1着12%以下・2着22%以上）｜2着', sec[b], w2 == b)
                elif r1 > 0: add('26 ふつうの選手｜2着', sec[b], w2 == b)
                if third is not None:
                    if r3 >= 0.22 and r1 + r2 <= 0.25: add('27 3着型（3着22%以上・2連対25%以下）｜3着', third[b], w3 == b)
                    else: add('27 ふつうの選手｜3着', third[b], w3 == b)
            # 10 人気選手の3着保険：その艇が1番人気（1着見立て50%以上）のとき、3着に入れた3連単の売れ方
            if third is not None and b == fav and win[b] >= 0.5:
                add('10 1番人気（50%以上）の艇の3着', third[b], w3 == b)
        # 8 券種混合：2連複 a=b と「3連単 a-b-x 4点＋2連単 b-a」の合成
        if len(tri) >= 100:
            for k, qo in qu.items():
                a, b = k.split('=')
                legs = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)] + [ex.get(f'{b}-{a}')]
                if None in legs or not all(legs): continue
                syn = 1 / sum(1 / v for v in legs); g = qo / syn
                if g >= 1.3 and qo <= 50:
                    wq = res.get('2連複') or ['', 0]
                    add('8 2連複が「3連単a-b-x 4点＋2連単b-a」より' + ('+30〜50%' if g < 1.5 else '+50%以上') + '高い（50倍まで）｜回収率用', 1, (wq[1] if wq[0] == k else 0) / 100)
json.dump(G, open(sys.argv[1], 'w'), ensure_ascii=False)
