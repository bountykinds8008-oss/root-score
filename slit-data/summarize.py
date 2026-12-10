# 日ごとの記録（days/*.json）から summary.json を作り直す
import json, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent
days = {}
for f in sorted((ROOT / 'days').glob('*.json')):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
        if any(r.get('res') for r in d.get('recs', [])):
            days[d['hd']] = d['agg']
    except Exception as e:
        print('skip', f.name, e)
JST = dt.timezone(dt.timedelta(hours=9))
(ROOT / 'summary.json').write_text(json.dumps({'updated': dt.datetime.now(JST).isoformat(timespec='minutes'), 'days': days}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('days', len(days))
