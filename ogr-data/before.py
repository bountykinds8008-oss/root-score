# 直前情報（展示タイム・チルト・部品交換・スタート展示・風・波）を、生データのレースについて集める
# 出力：ogr-data/before/YYYYMMDD.json  { hd, races: [ { j, r, ex:{b:秒}, tilt:{b}, parts:{b:[...]}, st:{b:"F.05"など}, wind, dir, wave, sky } ] }
import json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim import get, BASE
ROOT = Path(__file__).resolve().parent
RAW, OUT = ROOT / 'raw', ROOT / 'before'
OUT.mkdir(exist_ok=True)
txt = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h).replace('&nbsp;', ' ')).strip()
def nf(s):
    m = re.search(r'-?\d+(?:\.\d+)?', s or ''); return float(m.group()) if m else None
def parse(html):
    out = {'ex': {}, 'tilt': {}, 'parts': {}, 'st': {}}
    for tb in re.findall(r'<tbody class="is-fs12[^"]*">([\s\S]*?)</tbody>', html):
        rows = re.findall(r'<tr[^>]*>([\s\S]*?)</tr>', tb)
        if not rows: continue
        raw = re.findall(r'<td[^>]*>([\s\S]*?)</td>', rows[0]); c = [txt(x) for x in raw]
        if not c: continue
        b = c[0].translate(str.maketrans('１２３４５６', '123456'))[:1]
        if b not in '123456' or not b: continue
        ex = nf(c[4]) if len(c) > 4 else None
        if ex and 5 < ex < 9: out['ex'][b] = ex
        tl = nf(c[5]) if len(c) > 5 else None
        if tl is not None and ex: out['tilt'][b] = tl
        pr = [txt(x) for x in re.findall(r'<li[^>]*>([\s\S]*?)</li>', raw[7] if len(raw) > 7 else '')]
        pr = [x for x in pr if x]
        if pr: out['parts'][b] = pr
    for m in re.finditer(r'table1_boatImage1Number[^>]*>\s*(\d)\s*<[\s\S]*?table1_boatImage1Time[^>]*>([^<]*)<', html):
        if m.group(2).strip(): out['st'][m.group(1)] = m.group(2).strip()
    f = lambda p: (re.search(p, html) or [None, None])[1]
    out['wind'] = nf(f(r'is-wind">[\s\S]*?LabelData">([^<]*)<'))
    d = f(r'is-windDirection">\s*<p class="weather1_bodyUnitImage\s*is-wind(\d+)"'); out['dir'] = int(d) if d else None
    out['wave'] = nf(f(r'is-wave">[\s\S]*?LabelData">([^<]*)<'))
    out['sky'] = f(r'is-weather">[\s\S]*?LabelTitle">([^<]*)<')
    # 12/16追加：気温・水温（冬の寒い日にダッシュ勢が勝ちやすいか、を本当の気温で確かめるため）
    out['temp'] = nf(f(r'is-direction">[\s\S]*?LabelData">([^<]*)<'))
    out['wtemp'] = nf(f(r'is-waterTemperature">[\s\S]*?LabelData">([^<]*)<'))
    return out
def main():
    dates = [d for d in os.environ.get('DATES', '').split(',') if d]
    files = [f for f in sorted(RAW.glob('*.json')) if (not dates or f.stem in dates) and not (OUT / f.name).exists()]
    print('対象', len(files), '日', flush=True)
    for f in files:
        d = json.loads(f.read_text()); hd = d['hd']
        def one(r):
            try:
                o = parse(get(f"{BASE}/beforeinfo?rno={r['r']}&jcd={r['j']}&hd={hd}")); o['j'] = r['j']; o['r'] = r['r']; return o
            except Exception: return None
        with ThreadPoolExecutor(6) as ex: res = [x for x in ex.map(one, d['races']) if x and x['ex']]
        (OUT / f.name).write_text(json.dumps({'hd': hd, 'races': res}, ensure_ascii=False, separators=(',', ':')))
        print(hd, len(res), '/', len(d['races']), flush=True)
        if os.environ.get('SAVE_EACH'):
            os.system(f'git add ogr-data/before/{f.name} && git commit -q -m "直前情報 {hd}" && for i in 1 2 3 4 5; do git pull -q --rebase origin odds-app && git push -q origin HEAD:odds-app && break; sleep $((i*5)); done')
if __name__ == '__main__':
    main()
