# 隠れフライング：出走表では今期F0なのに、前の期（公式の「期別成績」の期間）にフライングがある選手
# 1) 生データのレースの出走表から、艇ごとの今期F数・L数を取る → ogr-data/hidf/YYYYMMDD.json {races:[{j,r,f:{b:F数}}]}
# 2) 出てきた選手全員の期別成績のフライング回数 → ogr-data/racers/seasonf.json {toban: F回数}
import json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim import get, BASE
ROOT = Path(__file__).resolve().parent
RAW, OUT = ROOT / 'raw', ROOT / 'hidf'
OUT.mkdir(exist_ok=True)
SF = ROOT / 'racers' / 'seasonf.json'
txt = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).strip()
def cur_f(html):
    i = html.find('is-tableFixed__3rdadd')
    if i < 0: return None
    out = {}
    for tb in re.findall(r'<tbody[^>]*>([\s\S]*?)</tbody>', html[i:html.find('</table>', i)]):
        c = re.findall(r'<td[^>]*>([\s\S]*?)</td>', tb)
        if len(c) < 4: continue
        b = txt(c[0]).translate(str.maketrans('１２３４５６', '123456'))[:1]
        m = re.search(r'F(\d)', txt(c[3]))
        if b in '123456' and b and m: out[b] = int(m.group(1))
    return out or None
def season_f(html):
    m = re.search(r'フライング回数\s*(?:</[^>]+>\s*<[^>]+>\s*)*([\d]+)回', html) or re.search(r'フライング回数[\s\S]{0,200}?(\d+)回', html)
    return int(m.group(1)) if m else None
def main():
    files = [f for f in sorted(RAW.glob('*.json')) if not (OUT / f.name).exists()]
    print('出走表', len(files), '日', flush=True)
    for f in files:
        d = json.loads(f.read_text()); hd = d['hd']
        def one(r):
            try: return {'j': r['j'], 'r': r['r'], 'f': cur_f(get(f"{BASE}/racelist?rno={r['r']}&jcd={r['j']}&hd={hd}"))}
            except Exception: return None
        with ThreadPoolExecutor(6) as ex: res = [x for x in ex.map(one, d['races']) if x and x['f']]
        (OUT / f.name).write_text(json.dumps({'hd': hd, 'races': res}, separators=(',', ':')))
        print(hd, len(res), flush=True)
    sf = json.loads(SF.read_text()) if SF.exists() else {}
    tobans = set()
    for f in RAW.glob('*.json'):
        for r in json.loads(f.read_text())['races']: tobans.update((r.get('t') or {}).values())
    need = sorted(t for t in tobans if t not in sf)
    print('選手', len(need), flush=True)
    def two(t):
        try: return t, season_f(get(f'https://www.boatrace.jp/owpc/pc/data/racersearch/season?toban={t}'))
        except Exception: return t, None
    with ThreadPoolExecutor(6) as ex:
        for t, v in ex.map(two, need):
            if v is not None: sf[t] = v
    SF.write_text(json.dumps(sf, separators=(',', ':')))
    print('done', len(sf), flush=True)
if __name__ == '__main__':
    main()
