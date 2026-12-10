# 記録する日付を決めて、並列で動かす組（chunk）に分ける
import json, os, datetime as dt
JST = dt.timezone(dt.timedelta(hours=9))
today = dt.datetime.now(JST).date()
f, t, parts = os.environ.get('FROM', ''), os.environ.get('TO', ''), int(os.environ.get('PARTS') or 1)
p = lambda s: dt.datetime.strptime(s, '%Y%m%d').date()
a = p(f) if f else today
b = p(t) if t else a
ds = []
while a <= b:
    ds.append(a.strftime('%Y%m%d')); a += dt.timedelta(days=1)
# 毎晩の自動記録：今日に加えて、まだ記録がない過去の日を新しい順に6日ずつ埋めていく（1年分まで）
if os.environ.get('EVENT') == 'schedule':
    from pathlib import Path
    have = {x.stem for x in (Path(__file__).resolve().parent / 'days').glob('*.json')}
    back = []
    for i in range(1, 366):
        d = (today - dt.timedelta(days=i)).strftime('%Y%m%d')
        if d not in have: back.append(d)
        if len(back) >= 6: break
    ds = [today.strftime('%Y%m%d')] + back
    parts = 2
parts = max(1, min(parts, len(ds)))
size = -(-len(ds) // parts)
chunks = [','.join(c) for c in (ds[i:i + size] for i in range(0, len(ds), size))]
print(json.dumps(chunks))
with open(os.environ['GITHUB_OUTPUT'], 'a') as o:
    o.write(f'chunks={json.dumps(chunks)}\n')
