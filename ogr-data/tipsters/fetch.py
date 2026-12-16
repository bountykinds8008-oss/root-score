# 個人の予想家の投稿を記録する（12/17、タクゾーさん「100%を超えている人を見つけて、その予想を組み込む」）
# note は各人の RSS（note.com/<ID>/rss）、アメブロは RSS（rssblog.ameba.jp/<ID>/rss20.xml）を、30分ごとに1回ずつ読む（負荷をかけない）
# 新しい投稿だけを ogr-data/tipsters/posts/YYYYMMDD.jsonl（投稿日・日本時間）に足す。採点は score.py
import json, time, re, html, urllib.request, datetime as dt, email.utils
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parent
JST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (compatible; boatrace-tipster-score/1.0; personal research, low frequency)'
SRC = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8', 'replace')
def text(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
def items(xml):
    root = ET.fromstring(xml)
    for it in root.iter('item'):
        g = lambda tag: (it.find(tag).text if it.find(tag) is not None else '') or ''
        body = ''
        for ch in it:
            if ch.tag.endswith('encoded') or ch.tag == 'description': body = max(body, ch.text or '', key=len)
        yield g('title'), g('link'), g('pubDate'), body
seen = set()
for f in (ROOT / 'posts').glob('*.jsonl'):
    for l in f.read_text(encoding='utf-8').splitlines():
        try: x = json.loads(l); seen.add(x['link'] + '|' + x['pub'])
        except Exception: pass
new = 0; fails = []
for kind, ids in (('note', SRC['note']), ('ameblo', SRC['ameblo'])):
    for i in ids:
        url = f'https://note.com/{i}/rss' if kind == 'note' else f'https://rssblog.ameba.jp/{i}/rss20.xml'
        try:
            xml = get(url)
            for title, link, pub, body in items(xml):
                try: t = email.utils.parsedate_to_datetime(pub).astimezone(JST)
                except Exception: continue
                key = link + '|' + t.isoformat()
                if key in seen: continue
                seen.add(key); new += 1
                rec = {'src': kind, 'id': i, 'title': text(title), 'link': link, 'pub': t.isoformat(), 'got': dt.datetime.now(JST).isoformat(timespec='seconds'), 'body': text(body)[:6000]}
                out = ROOT / 'posts' / f"{t.strftime('%Y%m%d')}.jsonl"; out.parent.mkdir(exist_ok=True)
                with out.open('a', encoding='utf-8') as fo: fo.write(json.dumps(rec, ensure_ascii=False) + '\n')
        except Exception as e:
            fails.append(f'{kind}/{i}: {e}')
        time.sleep(2)
print('new', new, 'fails', len(fails)); [print(' ', x) for x in fails]
