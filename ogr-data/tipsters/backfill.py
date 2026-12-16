# 予想家の過去の記事をさかのぼって取る（12/17、タクゾーさん「5年分のデータで今すぐ採点しろ」）
# 使い方：python backfill.py note/<ID> か ameblo/<ID>（GitHub Actions で1人ずつ並べて動かす）
# 出力：tipsters/archive/<src>_<ID>.jsonl（1行1記事：src,id,title,link,pub,got,body,archive）
#   過去の記事は「こちらが締切前に読んだ」証拠がないので got=pub（投稿時刻）として扱い、archive=True で本番の記録と分ける
#   2021/12 より古い記事は取らない（こちらの5年分の結果・オッズが 2021/12 から）
import json, re, sys, time, html, urllib.request, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent
JST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (compatible; boatrace-tipster-score/1.0; personal research, low frequency)'
SINCE = dt.datetime(2024, 12, 1, tzinfo=JST)   # 12/17 タクゾーさん：見るのは直近1〜2年（予想家は腕が上がる。昔のプラスは関係ない）
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ja'})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode('utf-8', 'replace')
def text(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
def page_text(h):
    h = re.sub(r'(?s)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    m = re.search(r'(?s)<article[^>]*>(.*?)</article>', h)
    return text(m.group(1) if m else h)[:20000]
src, who = sys.argv[1].split('/')
out = ROOT / 'archive' / f'{src}_{who}.jsonl'; out.parent.mkdir(exist_ok=True)
have = set()
if out.exists():
    for l in out.read_text(encoding='utf-8').splitlines():
        try: have.add(json.loads(l)['link'])
        except Exception: pass
fo = out.open('a', encoding='utf-8'); n = 0; t0 = time.time()
def save(title, link, pub, body):
    global n
    fo.write(json.dumps({'src': src, 'id': who, 'title': text(title), 'link': link, 'pub': pub.isoformat(), 'got': pub.isoformat(),
                         'body': body, 'archive': True}, ensure_ascii=False) + '\n'); fo.flush(); n += 1
def note():
    page = 1
    while True:
        j = json.loads(get(f'https://note.com/api/v2/creators/{who}/contents?kind=note&page={page}'))
        d = j.get('data') or {}; C = d.get('contents') or []
        if page == 1: print('keys', list(C[0].keys())[:40] if C else d, flush=True)
        old = False
        for c in C:
            pub = dt.datetime.fromisoformat(c.get('publishAt') or c.get('publish_at')).astimezone(JST)
            if pub < SINCE: old = True; continue
            link = c.get('noteUrl') or f"https://note.com/{who}/n/{c['key']}"
            if link in have: continue
            body = text(c.get('body') or '')
            try:   # 記事1本の無料部分
                v = json.loads(get(f"https://note.com/api/v3/notes/{c['key']}")).get('data') or {}
                body = max(body, text(v.get('body') or ''), key=len)
            except Exception as e:
                print('note body fail', link, e, flush=True)
            if len(body) < 50:
                try: body = max(body, page_text(get(link)), key=len)
                except Exception: pass
            save(c.get('name') or '', link, pub, body[:20000]); time.sleep(0.5)
        if old or d.get('isLastPage') or not C: break
        page += 1; time.sleep(0.5)
def ameblo():
    page = 1; seenlinks = set()
    while page < 400:
        h = get(f'https://ameblo.jp/{who}/entrylist.html' if page == 1 else f'https://ameblo.jp/{who}/entrylist-{page}.html')
        L = []
        for m in re.finditer(rf'https://ameblo\.jp/{re.escape(who)}/entry-\d+\.html|/{re.escape(who)}/entry-\d+\.html', h):
            u = m.group(0); u = u if u.startswith('http') else 'https://ameblo.jp' + u
            if u not in seenlinks: seenlinks.add(u); L.append(u)
        if page == 1: print('entrylist links', len(L), flush=True)
        if not L: break
        old = 0
        for u in L:
            if u in have: continue
            try: e = get(u)
            except Exception as ex: print('entry fail', u, ex, flush=True); continue
            m = re.search(r'"entry_created_datetime"\s*:\s*"([^"]+)"', e) or re.search(r'<time[^>]*datetime="([^"]+)"', e) \
                or re.search(r'"datePublished"\s*:\s*"([^"]+)"', e)
            if not m: print('no date', u, flush=True); continue
            pub = dt.datetime.fromisoformat(m.group(1).replace('Z', '+00:00'))
            pub = (pub if pub.tzinfo else pub.replace(tzinfo=JST)).astimezone(JST)
            if pub < SINCE: old += 1; continue
            tm = re.search(r'(?s)<title>(.*?)</title>', e); title = (tm.group(1) if tm else '').split('｜')[0]
            b = re.search(r'(?s)id="entryBody"[^>]*>(.*?)(?:<div[^>]*class="[^"]*(?:skin-entryFoot|js-entryFoot|_2Xl1Wpzd)|<footer|id="reblogArea")', e)
            body = text(b.group(1)) if b else page_text(e)
            save(title, u, pub, body[:20000]); time.sleep(0.5)
        if old and old == len([u for u in L if u not in have]): break
        page += 1; time.sleep(0.5)
        if time.time() - t0 > 5.5 * 3600: break
try:
    note() if src == 'note' else ameblo()
except Exception as e:
    print('FAIL', e, flush=True)
fo.close(); print(sys.argv[1], 'saved', n, 'in', int(time.time() - t0), 's', flush=True)
