# A級の過剰人気の検証：モーターが悪いA級は、オッズが示すほど勝っていないか？
import json
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
races = [r for f in sorted((ROOT / 'raw').glob('*.json')) for r in json.loads(f.read_text(encoding='utf-8'))['races'] if r.get('b') and r.get('ex')]

def heads(ex):  # 2連単オッズから見た「1着になる確率」（市場の見立て）
    p = defaultdict(float)
    for k, o in ex.items(): p[k[0]] += 1 / o
    s = sum(p.values()); return {k: v / s for k, v in p.items()}

def mgrade(m2):
    return '悪い(<30%)' if m2 < 30 else ('普通(30-40%)' if m2 < 40 else '良い(40%+)')

g = defaultdict(lambda: [0, 0.0, 0])   # 艇数, 市場の勝率合計, 実際の1着
for r in races:
    w = r['res'].get('2連単'); win = w[0][0] if w else None
    if not win: continue
    hp = heads(r['ex'])
    for b, info in r['b'].items():
        key = (info['c'] or '?', mgrade(info['m2']), '1号艇' if b == '1' else '2-6号艇')
        x = g[key]; x[0] += 1; x[1] += hp.get(b, 0); x[2] += (win == b)
print('級・モーター・枠：艇数／市場が見た1着率／実際の1着率／実際÷市場')
for k in sorted(g):
    n, pm, a = g[k]
    if n < 150: continue
    print(f'{k[0]} {k[1]} {k[2]}: {n}艇  市場{pm/n*100:.1f}%  実際{a/n*100:.1f}%  {a/pm:.2f}')

# 戦略：1番人気の頭がA級なのにモーターが悪い → その艇の頭を外して、人気上位の2連単を買う
def strat(maxm2, topn, cls=('A1', 'A2'), cap=150):
    n = back = hit = 0
    for r in races:
        ex = r['ex']; hp = heads(ex)
        fav = max(hp, key=hp.get); info = r['b'].get(fav)
        if not info or info['c'] not in cls or info['m2'] >= maxm2: continue
        w = r['res'].get('2連単')
        picks = [k for k, o in sorted(ex.items(), key=lambda kv: kv[1]) if k[0] != fav and o <= cap][:topn]
        for k in picks:
            n += 1
            if w and w[0] == k: hit += 1; back += w[1]
    return n, hit, back
print()
for maxm2 in [25, 30, 35]:
    for topn in [3, 5, 8]:
        n, h, bk = strat(maxm2, topn)
        print(f'1番人気がA級でモーター2連率{maxm2}%未満 → その艇の頭を外した人気上位{topn}点: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')

# 逆：1号艇がB級（人気が控えめになりがち）→ 1号艇の頭の2連単を買う
print()
def b1(cls, topn, minodds=0, others_a=None):
    n = back = hit = 0; days = defaultdict(lambda: [0, 0])
    for r in races:
        i = r['b'].get('1')
        if not i or i['c'] not in cls: continue
        if others_a is not None and sum(1 for k, v in r['b'].items() if k != '1' and v['c'] in ('A1', 'A2')) < others_a: continue
        w = r['res'].get('2連単')
        picks = [k for k, o in sorted(r['ex'].items(), key=lambda kv: kv[1]) if k[0] == '1' and o >= minodds][:topn]
        for k in picks:
            n += 1
            if w and w[0] == k: hit += 1; back += w[1]
    return n, hit, back
for cls in [('B1',), ('B1', 'B2')]:
    for oa in [None, 1, 2]:
        for topn in [1, 2, 3, 5]:
            n, h, bk = b1(cls, topn, 0, oa)
            print(f'1号艇{"/".join(cls)}{"" if oa is None else f"・外にA級{oa}人以上"} → 1号艇頭の人気上位{topn}点: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')

# 組み合わせ：2連単のズレ × 級
print()
def gapx(th, cond, cap=150):
    n = back = hit = 0
    for r in races:
        ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
        for pair, eo in ex.items():
            a, b = pair.split('-')
            legs = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)]
            if None in legs or eo > cap: continue
            if eo * sum(1 / v for v in legs) < th or not cond(a, b, B): continue
            n += 1
            if w and w[0] == pair: hit += 1; back += w[1]
    return n, hit, back
A = ('A1', 'A2')
cs = {
  '全部': lambda a, b, B: True,
  '頭がB級': lambda a, b, B: B[a]['c'] not in A,
  '頭がA級': lambda a, b, B: B[a]['c'] in A,
  '1号艇B級の1頭': lambda a, b, B: a == '1' and B['1']['c'] not in A,
  '買い目にモーター悪いA級(外枠)が入らず、外枠に該当A級がいる': lambda a, b, B: any(k != '1' and v['c'] in A and v['m2'] < 30 for k, v in B.items()) and all(not (B[x]['c'] in A and B[x]['m2'] < 30 and x != '1') for x in (a, b)),
}
for th in [1.3, 1.5]:
    for lbl, c in cs.items():
        n, h, bk = gapx(th, c)
        print(f'2連単ズレ+{round((th-1)*100)}%以上・{lbl}: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
