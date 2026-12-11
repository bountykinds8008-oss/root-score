# 選手のコース別成績を集める
# 1) 生データ（ogr-data/raw）の各レースに、艇ごとの登録番号（toban）を足す
# 2) 出てきた選手全員の「コース別成績」（1〜6コースの1着率・2連対率・3連対率・進入率）を取る
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim import get, BASE  # 同じ取り方（リトライ付き）を使う

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'raw'
OUT = ROOT / 'racers'; OUT.mkdir(exist_ok=True)
CF = OUT / 'course.json'
POOL = int(os.environ.get('POOL', '8'))

def tobans(html):
    i = html.find('is-tableFixed__3rdadd')
    if i < 0: return None
    block = html[i:html.find('</table>', i)]
    out = {}
    for tb in re.findall(r'<tbody[^>]*>([\s\S]*?)</tbody>', block):
        c = re.findall(r'<td[^>]*>([\s\S]*?)</td>', tb)
        if not c: continue
        b = re.sub(r'<[^>]+>', '', c[0]).strip().translate(str.maketrans('１２３４５６', '123456'))
        t = re.search(r'toban=(\d+)', tb)
        if b in list('123456') and t: out[b] = t.group(1)
    return out if len(out) >= 5 else None

def parse_course(html):
    bars = [x.split('</div>')[0] for x in html.split('table1_progress2Bar')[1:]]
    if len(bars) < 12: return None
    def width(bar):
        return [float(w) for w in re.findall(r'width:\s*([\d.]+)%', bar)]
    entry = [0] + [(width(b) or [0])[0] for b in bars[:6]]
    win, top2, top3 = [0], [0], [0]
    for bar in bars[6:12]:
        seg = [0, 0, 0, 0]; i = 0
        for m in re.finditer(r'<span[^>]*style="[^"]*width:\s*([\d.]+)%[^"]*"[^>]*>(?:\s*<span[^>]*class="[^"]*?(\d)["\s][^>]*>)?', bar):
            k = int(m.group(2)) if m.group(2) else (i := i + 1)
            if 1 <= k <= 3: seg[k] = float(m.group(1))
        win.append(seg[1]); top2.append(seg[1] + seg[2]); top3.append(seg[1] + seg[2] + seg[3])
    if not any(win[1:]) and not any(top3[1:]): return None
    return {'entry': entry, 'win': win, 'top2': top2, 'top3': top3}

def main():
    files = sorted(RAW.glob('*.json'))
    # 1) toban を足す
    todo = []
    for f in files:
        d = json.loads(f.read_text(encoding='utf-8'))
        if all(r.get('t') for r in d['races']): continue
        todo.append((f, d))
    print(f'toban を足すファイル: {len(todo)}', flush=True)
    for f, d in todo:
        hd = d['hd']
        def one(r):
            if r.get('t'): return
            try: r['t'] = tobans(get(f"{BASE}/racelist?rno={r['r']}&jcd={r['j']}&hd={hd}"))
            except Exception: r['t'] = None
        with ThreadPoolExecutor(POOL) as ex: list(ex.map(one, d['races']))
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        print(hd, sum(1 for r in d['races'] if r.get('t')), '/', len(d['races']), flush=True)
    # 2) コース別成績
    cache = json.loads(CF.read_text(encoding='utf-8')) if CF.exists() else {}
    all_t = set()
    for f in files:
        for r in json.loads(f.read_text(encoding='utf-8'))['races']:
            all_t.update((r.get('t') or {}).values())
    need = sorted(t for t in all_t if t not in cache)
    print(f'選手 {len(all_t)}人（新しく取る {len(need)}人）', flush=True)
    def fetch(t):
        try: return t, parse_course(get(f'https://www.boatrace.jp/owpc/pc/data/racersearch/course?toban={t}'))
        except Exception: return t, None
    with ThreadPoolExecutor(POOL) as ex:
        for i, (t, v) in enumerate(ex.map(fetch, need)):
            if v: cache[t] = v
            if i % 200 == 0: print('course', i, flush=True)
    cache['_updated'] = time.strftime('%Y-%m-%d')
    CF.write_text(json.dumps(cache, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('done', len(cache) - 1, flush=True)

if __name__ == '__main__':
    main()
