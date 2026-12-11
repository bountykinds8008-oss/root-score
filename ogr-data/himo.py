# 紐割れの検証：本線（a-b）の3連単 a-b-x のうち、
# 力が同じくらいの他の紐に比べて、なぜか売れていない（オッズが高い）1点だけを買ったら？
import json, statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parent
races = [r for f in sorted((ROOT / 'raw').glob('*.json')) for r in json.loads(f.read_text(encoding='utf-8'))['races']]

def power(b):
    # 3着に来る力のめやす：全国2連率＋モーター2連率の半分（データが無ければ None）
    return None if not b else b['g2'] + b['m2'] * 0.5

def picks(r, exmax, oddsr, pw, ex_rank):
    ex, tri, B, res = r['ex'], r['tri'], r.get('b'), r['res']
    if not B or not ex: return []
    out = []
    pairs = sorted(ex.items(), key=lambda kv: kv[1])[:ex_rank]   # 人気上位の2連単＝本線
    for pair, eo in pairs:
        if eo > exmax: continue
        a, b = pair.split('-')
        legs = [(x, tri.get(f'{a}-{b}-{x}'), power(B.get(x))) for x in '123456' if x not in (a, b)]
        legs = [l for l in legs if l[1] and l[2] is not None]
        if len(legs) < 4: continue
        for x, o, p in legs:
            sib = [l for l in legs if l[0] != x]
            # 力が同じくらい以上の兄弟（力の差 pw 以内か、それより弱い）と比べる
            near = [l for l in sib if l[2] >= p - pw and l[2] <= p + pw] or []
            if len(near) < 1: continue
            med = st.median(l[1] for l in near)
            if o >= med * oddsr and o <= 150:
                k = f'{a}-{b}-{x}'
                hit = res.get('3連単')
                out.append({'k': k, 'o': o, 'pay': hit[1] if hit and hit[0] == k else 0})
    return out

def line(lbl, xs):
    n = len(xs); h = sum(1 for b in xs if b['pay']); back = sum(b['pay'] for b in xs)
    if not n: return f'{lbl}: なし'
    return f'{lbl}: {n}点 的中{h}（{h/n*100:.1f}%） 回収率{back/(n*100)*100:.1f}%'

nb = sum(1 for r in races if r.get('b'))
print(f'{len(races)}レース（選手データあり {nb}）')
for exmax in [8, 15, 30]:
    for ex_rank in [1, 3]:
        for pw in [5, 10]:
            for oddsr in [1.3, 1.5, 2.0]:
                xs = [x for r in races for x in picks(r, exmax, oddsr, pw, ex_rank)]
                print(line(f'本線{ex_rank}番人気まで・2連単{exmax}倍以下・力の差{pw}以内・兄弟の{oddsr}倍以上', xs))
