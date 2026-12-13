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
(ROOT / 'racers' / 'form.json').write_text(json.dumps({'_updated': d1, '_note': '直近30日の2連対率と出走数（8走以上の選手）', 'd': out, 'ban': ban}, separators=(',', ':')))
print('form.json', len(out), '人', '展示番長', len(ban), '人', d0, '〜', d1)
