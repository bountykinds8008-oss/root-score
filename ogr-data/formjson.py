# 毎朝：公式の競走成績（K）から、選手ごとの直近30日の2連対率と出走数を作る → ogr-data/racers/form.json
import json, datetime as dt
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kfile
ROOT = Path(__file__).resolve().parent
today = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)).date()
d0 = (today - dt.timedelta(days=30)).strftime('%Y%m%d'); d1 = today.strftime('%Y%m%d')
H = {}
for f in sorted((ROOT / 'official' / 'K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if not d0 <= d < d1: continue
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            h = H.setdefault(x['toban'], [0, 0]); h[1] += 1; h[0] += x['pos'].isdigit() and int(x['pos']) <= 2
out = {t: [round(a / n, 3), n] for t, (a, n) in H.items() if n >= 8}
# 展示番長：過去30走で「本番の着順 − 展示の順位」の平均が+0.8以上（展示は良いのに本番で負ける）
E = {}
for f in sorted((ROOT / 'official' / 'K').glob('K*.txt')):
    if '20' + f.stem[1:] >= d1: continue
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        ex = {b: x['ex'] for b, x in r['boats'].items() if x['ex']}
        if len(ex) < 6: continue
        rk = {b: i + 1 for i, b in enumerate(sorted(ex, key=ex.get))}
        for b, x in r['boats'].items():
            E.setdefault(x['toban'], []).append((int(x['pos']) if x['pos'].isdigit() else 6) - rk[b])
ban = sorted(t for t, xs in E.items() if len(xs[-30:]) >= 12 and sum(xs[-30:]) / len(xs[-30:]) >= 0.8)
# 踏み込む型・控える型：過去20走の「本番ST − 展示ST」の平均（直前情報 before と K を合わせる）。全体の3分の1ずつで分ける
import re, statistics as stt
def stv(x):
    if not x: return None
    x = x.strip(); dg = re.sub(r'[^\d]', '', x)
    if not dg: return None
    v = float('0.' + dg[-2:]); return -v if x.startswith('F') else v
KS = {}
for f in sorted((ROOT / 'official' / 'K').glob('K*.txt')):
    dd = '20' + f.stem[1:]
    if dd >= d1: continue
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['st'] is not None and not x['F']: KS[(dd, r['j'], r['r'], b)] = (x['toban'], x['st'])
HS = {}
for f in sorted((ROOT / 'before').glob('*.json')):
    dd = f.stem
    if dd >= d1: continue
    for x in json.loads(f.read_text())['races']:
        for b, s in (x.get('st') or {}).items():
            e = stv(s); k = KS.get((dd, x['j'], x['r'], b))
            if e is None or e <= 0 or not k: continue
            HS.setdefault(k[0], []).append(k[1] - e)
MS = {t: stt.mean(v[-20:]) for t, v in HS.items() if len(v) >= 8}
hikae, fumi = [], []
if len(MS) > 30:
    vs = sorted(MS.values()); q0, q1 = vs[len(vs) // 3], vs[2 * len(vs) // 3]
    fumi = sorted(t for t, m in MS.items() if m <= q0); hikae = sorted(t for t, m in MS.items() if m >= q1)
# 12/15追加：いつものST（過去400日・Fを除く）。全体は直近60走（15走以上）、スロー（1〜3コース）・ダッシュ（4〜6コース）は直近40走（8走以上）。st5.py と同じ作り方
d400 = (today - dt.timedelta(days=400)).strftime('%Y%m%d'); SH = {}
for f in sorted((ROOT / 'official' / 'K').glob('K*.txt')):
    dd = '20' + f.stem[1:]
    if not d400 <= dd < d1: continue
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['st'] is not None and not x['F'] and x['st'] > 0: SH.setdefault(x['toban'], []).append((x['course'], x['st']))
stp = {}
for t, xs in SH.items():
    ok = [v for c, v in xs][-60:]
    if len(ok) < 15: continue
    sl = [v for c, v in xs if c <= 3][-40:]; da = [v for c, v in xs if c >= 4][-40:]
    stp[t] = [round(stt.mean(ok), 4), round(stt.mean(sl), 4) if len(sl) >= 8 else None, round(stt.mean(da), 4) if len(da) >= 8 else None]
# 12/16追加（v10.9）：生年月日（公式の期別成績 official/fan から、YYYYMMDD）。アプリの計算の年齢に使う
from agefeat import births
birth = births(ROOT)
(ROOT / 'racers' / 'form.json').write_text(json.dumps({'_updated': d1, '_note': '直近30日の2連対率と出走数（8走以上の選手）', 'd': out, 'ban': ban, 'fumi': fumi, 'hikae': hikae, 'st': stp, 'birth': birth}, separators=(',', ':')))
print('form.json', len(out), '人', 'いつものST', len(stp), '人', '展示番長', len(ban), '人', '踏み込む', len(fumi), '控える', len(hikae), d0, '〜', d1)
