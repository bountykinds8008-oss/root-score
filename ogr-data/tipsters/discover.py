# 予想家を増やす（12/17、目標100〜200人）：note の検索とハッシュタグ、アメブロの検索から、
# 競艇・ボートレースの予想を何度も出している人を集めて tipsters/sources_more.json に書く（GitHub Actions で動かす）
import json, re, time, urllib.request, urllib.parse
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parent
UA = 'Mozilla/5.0 (compatible; boatrace-tipster-score/1.0; personal research, low frequency)'
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ja'})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode('utf-8', 'replace')
WORDS = ['競艇予想', 'ボートレース予想', '競艇', 'ボートレース', '競艇無料予想', '舟券', '競艇予想屋']
BOAT = re.compile(r'競艇|ボートレース|舟券|[0-9０-９]{1,2}[RＲ]|桐生|戸田|江戸川|平和島|多摩川|浜名湖|蒲郡|常滑|三国|びわこ|住之江|尼崎|鳴門|丸亀|児島|宮島|徳山|下関|若松|芦屋|福岡|唐津|大村')
note = Counter(); ameb = Counter()
for w in WORDS:
    q = urllib.parse.quote(w)
    for page in range(1, 31):   # ハッシュタグ（新しい順）
        try:
            j = json.loads(get(f'https://note.com/api/v3/hashtags/{q}/notes?order=new&page={page}&paid_only=false'))
            C = (j.get('data') or {}).get('notes') or []
        except Exception as e:
            print('tag fail', w, page, e, flush=True); break
        if not C: break
        for c in C:
            u = (c.get('user') or {}).get('urlname')
            if u and BOAT.search(c.get('name') or ''): note[u] += 1
        time.sleep(1)
    for start in range(0, 1000, 20):   # 検索
        try:
            j = json.loads(get(f'https://note.com/api/v3/searches?context=note&q={q}&size=20&start={start}&sort=new'))
            C = ((j.get('data') or {}).get('notes') or {}).get('contents') or []
        except Exception as e:
            print('search fail', w, start, e, flush=True); break
        if not C: break
        for c in C:
            u = (c.get('user') or {}).get('urlname')
            if u and BOAT.search(c.get('name') or ''): note[u] += 1
        time.sleep(1)
    for page in range(1, 21):   # アメブロの記事検索
        try:
            h = get(f'https://search.ameba.jp/search/entry/{q}.html?p={page}&sortField=1')
        except Exception as e:
            print('ameba fail', w, page, e, flush=True); break
        ids = re.findall(r'https?://ameblo\.jp/([A-Za-z0-9_-]+)/entry-\d+\.html', h)
        if not ids: print('ameba none', w, page, len(h), flush=True); break
        for i in ids: ameb[i] += 1
        time.sleep(1)
    print(w, 'note', len(note), 'ameblo', len(ameb), flush=True)
S = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
N = [u for u, n in note.most_common() if n >= 3 and u not in S['note']][:220]
A = [u for u, n in ameb.most_common() if n >= 2 and u not in S['ameblo']][:120]
(ROOT / 'sources_more.json').write_text(json.dumps({'note': N, 'ameblo': A, 'counts': {'note': dict(note.most_common(400)), 'ameblo': dict(ameb.most_common(200))}},
                                                    ensure_ascii=False, indent=1), encoding='utf-8')
print('候補 note', len(N), 'ameblo', len(A))
