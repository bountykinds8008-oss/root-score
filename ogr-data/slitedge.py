# SLITの予想をボートエッジに置き換えたら（12/16夜、タクゾーさん）：SLITの記録（slit-data/days）と同じ日の締切オッズで、ボートエッジ v10.17 の買い目を出し、SLITの判定で分ける
# 使い方：python3 slitedge.py <fast5の読み込み済みファイル> <slit-data/days のフォルダ>
import sys, json, pickle, glob
from pathlib import Path
from collections import defaultdict
OG = Path(__file__).resolve().parent; sys.path.insert(0, str(OG))
import report2
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
R0 = report2.load_racers()
d = pickle.load(open(sys.argv[1], 'rb'))
SL = {}
for f in glob.glob(str(Path(sys.argv[2]) / '*.json')):
    x = json.load(open(f))
    for r in x['recs']: SL[(x['hd'], r['k'])] = r
rows = []; nr = 0
for s in d['RACES']:
    sl = SL.get((s['_d'], f"{s['jcd']}-{s['r']}"))
    if not sl: continue
    nr += 1
    ts, lv = report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())
    for t in ts:
        if t['type'] == '複勝': continue
        rows.append(dict(t=t['type'], k=t['combo'], st=t['stake'], back=t['pay'] * t['stake'] // 100, are=sl['are'], kata=sl['kata'], typ=sl.get('type'), lv=lv))
def roi(xs): c = sum(x['st'] for x in xs); b = sum(x['back'] for x in xs); return (b / c * 100 if c else 0), c, b
r0, c0, b0 = roi(rows)
print(f'SLITの記録と重なるレース {nr}・ボートエッジの買い目 {len(rows)}点：回収率{r0:.1f}%（買い{c0:,}・利益{b0-c0:+,}）')
def show(nm, f):
    xs = [x for x in rows if f(x)]; r, c, b = roi(xs); rest = [x for x in rows if not f(x)]; rr = roi(rest)[0]
    print(f'  {nm}: {len(xs)}点 回収率{r:.1f}%  （これだけ外すと全体{rr:.1f}%）')
show('SLITが「堅い」と判定', lambda x: x['kata'] >= x['are'])
show('SLITが「荒れる」と判定', lambda x: x['are'] > x['kata'])
for lo, hi in ((0, 60), (60, 70), (70, 80), (80, 90), (90, 101)): show(f'堅さ{lo}〜{hi - 1}点', lambda x, lo=lo, hi=hi: lo <= x['kata'] < hi)
for lo, hi in ((0, 40), (40, 50), (50, 60), (60, 70), (70, 101)): show(f'荒れ度{lo}〜{hi - 1}点', lambda x, lo=lo, hi=hi: lo <= x['are'] < hi)
show('堅いレースで頭1号艇の2連単', lambda x: x['kata'] >= x['are'] and x['t'] == '2連単' and x['k'][0] == '1')
show('堅いレースで頭が1号艇以外の2連単', lambda x: x['kata'] >= x['are'] and x['t'] == '2連単' and x['k'][0] != '1')
show('荒れるレースで頭1号艇の2連単', lambda x: x['are'] > x['kata'] and x['t'] == '2連単' and x['k'][0] == '1')
show('荒れるレースで頭が1号艇以外の2連単', lambda x: x['are'] > x['kata'] and x['t'] == '2連単' and x['k'][0] != '1')
show('荒れる（頭荒れ）で頭が1号艇以外', lambda x: x['are'] > x['kata'] and x['typ'] == '頭荒れ' and x['t'] == '2連単' and x['k'][0] != '1')
show('2連複・堅い', lambda x: x['kata'] >= x['are'] and x['t'] == '2連複')
show('2連複・荒れる', lambda x: x['are'] > x['kata'] and x['t'] == '2連複')
