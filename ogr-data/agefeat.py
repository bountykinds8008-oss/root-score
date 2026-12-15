# 年齢の要素（12/16、v10.9）。odds.js の edgeRatios と同じ並び・同じ計算にすること
# 生年月日は official/fan（公式の期別成績）から。新しい期のファイルが優先
import datetime as dt
from pathlib import Path
AGE_NAMES = ['年齢(10歳単位)', '年齢不明', '2〜6号艇×年齢', '24歳以下×4〜6号艇', '29歳以下×1号艇', '50歳以上×A級']
def births(root=Path(__file__).resolve().parent):
    import fan
    out = {}
    for f in sorted((root / 'official' / 'fan').glob('fan*.txt')):
        for r in fan.load(f):
            b = r.get('birth') or ''
            if len(b) != 6 or not b.isdigit(): continue
            y = int(b[:2]) + (1925 if r.get('era') == 'S' else 1988 if r.get('era') == 'H' else 2018 if r.get('era') == 'R' else 0)
            if y < 1930: continue
            out[r['toban']] = f'{y:04d}{b[2:]}'
    return out
def age_at(birth, d):
    if not birth: return None
    try: bd = dt.date(int(birth[:4]), int(birth[4:6]), int(birth[6:])); dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    except ValueError: return None
    return (dd - bd).days / 365.25
def age_feats(b, cls, age):
    k = age is not None
    return [(age - 40) / 10 if k else 0, not k, (age - 40) / 10 if (k and b != '1') else 0,
            k and b in '456' and age < 25, k and b == '1' and age < 30, k and age >= 50 and cls in ('A1', 'A2')]
