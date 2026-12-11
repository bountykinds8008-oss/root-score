# 単勝・複勝・拡連複のオッズと払戻を集める（生データ ogr-data/raw のレースが対象）
# 出力：ogr-data/ext/YYYYMMDD.json　{ hd, races: [ { j, r, tan:{b:odds}, fuku:{b:[lo,hi]}, wide:{"a=b":[lo,hi]}, pay:{tan:[[b,pay]], fuku:[[b,pay]], wide:[["a=b",pay]]} } ] }
import json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sim import get, BASE

ROOT = Path(__file__).resolve().parent
RAW, OUT = ROOT / 'raw', ROOT / 'ext'
OUT.mkdir(exist_ok=True)
POOL = int(os.environ.get('POOL', '6'))

def cells(row):
    return re.findall(r'<td([^>]*)>([\s\S]*?)</td>', row)
def text(h):
    return re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', h).replace('&nbsp;', ''))
def rng(s):
    m = re.match(r'([\d.]+)(?:-([\d.]+))?$', s)
    if not m: return None
    lo = float(m.group(1)); hi = float(m.group(2) or m.group(1))
    return [lo, hi]

def parse_tf(html):
    tan, fuku = {}, {}
    parts = html.split('title7_mainLabel')
    for p in parts[1:]:
        kind = '単勝' if p.lstrip('">').startswith('単勝') else ('複勝' if p.lstrip('">').startswith('複勝') else None)
        if not kind: continue
        tbl = p[:p.find('</table>')]
        for tb in re.findall(r'<tbody[^>]*>([\s\S]*?)</tbody>', tbl):
            c = cells(tb)
            if len(c) < 3: continue
            b = text(c[0][1]); v = rng(text(c[-1][1]))
            if b in list('123456') and v:
                if kind == '単勝': tan[b] = v[0]
                else: fuku[b] = v
    return tan, fuku

def parse_wide(html):
    out = {}
    i = html.find('oddsPoint')
    if i < 0: return out
    tbl = html[html.rfind('<table', 0, i):html.find('</table>', i)]
    for row in re.findall(r'<tr[^>]*>([\s\S]*?)</tr>', tbl.split('<tbody', 1)[-1]):
        c = cells(row)
        for col in range(6):
            if 2 * col + 1 >= len(c): break
            num, val = c[2 * col], c[2 * col + 1]
            if 'oddsPoint' not in val[0]: continue
            a, b = str(col + 1), text(num[1])
            v = rng(text(val[1]))
            if b in list('123456') and v and a != b:
                out['='.join(sorted([a, b]))] = v
    return out

def parse_pay(html):
    pay = {}
    for t, key in [('単勝', 'tan'), ('複勝', 'fuku'), ('拡連複', 'wide')]:
        i = html.find(f'>{t}</td>')
        if i < 0: continue
        seg = html[i:html.find('</tbody>', i)]
        lst = []
        for row in re.findall(r'numberSet1_row">([\s\S]*?)</div>[\s\S]*?is-payout1">&yen;([\d,]+)', seg):
            nums = re.findall(r'numberSet1_number[^>]*>(\d)<', row[0])
            if nums: lst.append(['='.join(sorted(nums)) if len(nums) > 1 else nums[0], int(row[1].replace(',', ''))])
        pay[key] = lst
    return pay

def one(hd, r):
    q = f"rno={r['r']}&jcd={r['j']}&hd={hd}"
    try:
        tan, fuku = parse_tf(get(f'{BASE}/oddstf?{q}'))
        wide = parse_wide(get(f'{BASE}/oddsk?{q}'))
        pay = parse_pay(get(f'{BASE}/raceresult?{q}'))
        if not tan: return None
        return {'j': r['j'], 'r': r['r'], 'tan': tan, 'fuku': fuku, 'wide': wide, 'pay': pay}
    except Exception:
        return None

def main():
    dates = [d for d in os.environ.get('DATES', '').split(',') if d]
    files = [f for f in sorted(RAW.glob('*.json')) if (not dates or f.stem in dates) and not (OUT / f.name).exists()]
    print('対象', len(files), '日', flush=True)
    for f in files:
        d = json.loads(f.read_text(encoding='utf-8')); hd = d['hd']
        with ThreadPoolExecutor(POOL) as ex:
            res = [x for x in ex.map(lambda r: one(hd, r), d['races']) if x]
        (OUT / f.name).write_text(json.dumps({'hd': hd, 'races': res}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        print(hd, len(res), '/', len(d['races']), flush=True)
        if os.environ.get('SAVE_EACH'):
            os.system(f'git add ogr-data/ext/{f.name} && git commit -q -m "単勝・複勝・拡連複 {hd}" && '
                      'for i in 1 2 3 4 5; do git pull -q --rebase origin odds-app && git push -q origin HEAD:odds-app && break; sleep $((i*5)); done')

if __name__ == '__main__':
    main()
