# 毎朝：公式の競走成績（K）から、選手ごとの直近30日の2連対率と出走数を作る → ogr-data/racers/form.json
import json, datetime as dt
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kfile
ROOT = Path(__file__).resolve().parent
today = (dt.datetime.utcnow() + dt.timedelta(hours=9)).date()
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
(ROOT / 'racers' / 'form.json').write_text(json.dumps({'_updated': d1, '_note': '直近30日の2連対率と出走数（8走以上の選手）', 'd': out}, separators=(',', ':')))
print('form.json', len(out), '人', d0, '〜', d1)
