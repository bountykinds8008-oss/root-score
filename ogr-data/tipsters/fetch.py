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
if (ROOT / 'sources_more.json').exists():   # 12/17：検索で増やした予想家（discover.py）
    _m = json.loads((ROOT / 'sources_more.json').read_text(encoding='utf-8'))
    for _k in ('note', 'ameblo'): SRC[_k] = SRC[_k] + [i for i in _m.get(_k, []) if i not in SRC[_k]]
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
        time.sleep(1)
# 記事のページも読む（RSSの本文は途中で切れていることが多い。無料で見られる部分の買い目を取るため）。まだ読んでいない投稿だけ、新しい順に1回に最大150件
# 読んだ時刻を page_got に残す（記事はあとから書き足されることがあるので、採点は「締切前に読めた中身」だけ使う）
def page_text(h):
    h = re.sub(r'(?s)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    m = re.search(r'(?s)<article[^>]*>(.*?)</article>', h)
    return text(m.group(1) if m else h)[:15000]
done = 0
lim = (dt.datetime.now(JST) - dt.timedelta(days=1)).strftime('%Y%m%d')   # 12/17：採点に使えるのは前の日と今日の投稿だけなので、それより古いページは読まない
for f in sorted((ROOT / 'posts').glob('*.jsonl'), reverse=True):
    if f.stem < lim: continue
    L = [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
    ch = False
    for x in L:
        if 'page' in x or done >= 150: continue
        try: x['page'] = page_text(get(x['link'])); x['page_got'] = dt.datetime.now(JST).isoformat(timespec='seconds')
        except Exception as e: x['page'] = ''; x['page_err'] = str(e)[:200]
        ch = True; done += 1; time.sleep(2)
    if ch: f.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L), encoding='utf-8')
# 12/17：書き換えの確認。22時以降の回で、今日の投稿のページをもう一度読んで page_late に残す（締切前に読んだ page と比べる：verify.py）
late = 0
if dt.datetime.now(JST).hour >= 22:
    f = ROOT / 'posts' / f"{dt.datetime.now(JST).strftime('%Y%m%d')}.jsonl"
    if f.exists():
        L = [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
        for x in L:
            if 'page_late' in x or not x.get('page_got') or late >= 400: continue
            try: x['page_late'] = page_text(get(x['link'])); x['page_late_got'] = dt.datetime.now(JST).isoformat(timespec='seconds')
            except Exception as e: x['page_late'] = ''; x['page_err'] = str(e)[:200]
            late += 1; time.sleep(1)
        f.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L), encoding='utf-8')
print('new', new, 'pages', done, 'late', late, 'fails', len(fails)); [print(' ', x) for x in fails]
