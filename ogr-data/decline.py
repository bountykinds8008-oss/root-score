# 選手1人ずつの「衰えの兆候」（12/16夜、タクゾーさん「年齢で区切るな。その人が衰えてきている兆候をデータで見ろ」）
# 本人の過去と比べる：①2連対の力（コースの平均を引いた残り）がここ半年で、その前の1年より落ちたか ②スタート（ST）がここ半年で、その前の1年より遅くなったか
# 公式成績（K 2021/11〜）だけで、その日より前のレースから作る。確かめは ogr-history の締切2連単オッズ（見立て）と実際の着順
# 使い方：python3 decline.py <ogr-history を展開したフォルダ>
import sys, json, gzip, bisect, datetime as dt
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
HIST = defaultdict(list)   # 登番 -> [(日付, 2連対の残り, ST)]
CR = defaultdict(lambda: [0, 0]); TOB = {}
RACES = []
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        TOB[(d, r['j'], int(r['r']))] = {b: x['toban'] for b, x in r['boats'].items()}
        RACES.append((d, r['boats']))
        for b, x in r['boats'].items():
            c = x.get('course')
            if c and x['pos'].isdigit(): CR[c][0] += 1; CR[c][1] += int(x['pos']) <= 2
P2 = {c: v[1] / v[0] for c, v in CR.items() if v[0]}
for d, boats in RACES:
    for b, x in boats.items():
        c = x.get('course')
        if not c or c not in P2 or not x['pos'].isdigit(): continue
        st = x['st'] if (x['st'] is not None and not x['F'] and x['st'] > 0) else None
        HIST[x['toban']].append((d, (int(x['pos']) <= 2) - P2[c], st))
DAYS = {t: [h[0] for h in v] for t, v in HIST.items()}
def back(d, n): return (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=n)).strftime('%Y%m%d')
CACHE = {}
def sign(t, d):
    k = (t, d)
    if k in CACHE: return CACHE[k]
    h = HIST.get(t); out = None
    if h:
        ds = DAYS[t]; i0 = bisect.bisect_left(ds, back(d, 540)); i1 = bisect.bisect_left(ds, back(d, 180)); i2 = bisect.bisect_left(ds, d)
        old, new = h[i0:i1], h[i1:i2]
        if len(old) >= 40 and len(new) >= 30:
            dw = sum(x[1] for x in new) / len(new) - sum(x[1] for x in old) / len(old)
            so = [x[2] for x in old if x[2] is not None]; sn = [x[2] for x in new if x[2] is not None]
            ds_ = (sum(sn) / len(sn) - sum(so) / len(so)) if len(so) >= 30 and len(sn) >= 20 else 0
            out = (dw, ds_)
    CACHE[k] = out; return out
def kind(s):
    if s is None: return '記録不足'
    dw, dst = s
    if dw <= -0.08 and dst >= 0.015: return '下り坂（力もSTも落ちた）'
    if dw <= -0.08: return '下り坂（力が落ちた）'
    if dst >= 0.02: return '下り坂（STが遅くなった）'
    if dw >= 0.08: return '上り坂（力が上がった）'
    return '保っている'
from agefeat import births, age_at
BR = births()
S = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])   # 回数, 1着の見立て, 1着, 2着内の見立て, 2着内
for f in sorted(H.glob('raw/*/*.json.gz')):
    d = f.name[:8]
    if not '20240130' <= d <= '20260709': continue
    for r in json.load(gzip.open(f))['races']:
        ex, res = r.get('ex') or {}, r.get('res') or {}
        if len([v for v in ex.values() if v]) < 30 or not res.get('2連単'): continue
        tb = TOB.get((d, r['j'], int(r['r'])))
        if not tb: continue
        q = {k: 1 / v for k, v in ex.items() if v}; z = sum(q.values())
        win = res['2連単'][0].split('-')
        for b in '123456':
            t = tb.get(b)
            if not t: continue
            p1 = sum(v for k, v in q.items() if k[0] == b) / z; p2 = sum(v for k, v in q.items() if b in k.split('-')) / z
            kd = kind(sign(t, d)); grp = '1号艇' if b == '1' else '2〜6号艇'
            ag = age_at(BR.get(t) or '', d); ab = '?' if ag is None else '〜29歳' if ag < 30 else '30代' if ag < 40 else '40代' if ag < 50 else '50歳〜'
            k2 = '下り坂' if kd.startswith('下り坂') else kd
            for key in ((grp, kd), ('全艇', kd), (grp + ' 年齢別', k2 + '・' + ab)):
                x = S[key]; x[0] += 1; x[1] += p1; x[2] += win[0] == b; x[3] += p2; x[4] += b in win
print('1着・2着内の「実際÷オッズの見込み」（1より上＝オッズが見落として来ている、下＝売れすぎ）2024/1/30〜2026/7/9')
for k in sorted(S):
    n, e1, a1, e2, a2 = S[k]
    print(f'  {k[0]} {k[1]}: {n:,}走 1着 {a1 / e1:.2f}  2着内 {a2 / e2:.2f}')
