# 100%を超えた予想家は「なぜ」超えているのか（12/17）
# 使い方：python factor5.py <fast5のキャッシュのフォルダ>   （先に score5.py で picks5.pkl を作る）
# 考え方：その人の目を「券種×頭（1着の艇）×締切オッズ帯」に分け、5年分の全レースで同じ区分を全部買ったときの回収率（市場の基準）と比べる
#   基準どおり → その区分を選んでいるだけ（オッズの癖）。基準より上 → 同じ区分の中で当たる目を選べている（オッズに入っていない何か）
import sys, json, pickle
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent; CACHE = Path(sys.argv[1])
def band(o):
    for x in (3, 5, 10, 20, 50, 100, 200):
        if o < x: return x
    return 999
OK = {'2連単': 'ex', '2連複': 'qu', '3連単': 'tri'}
BF = CACHE / 'base5.pkl'
if BF.exists(): BASE = pickle.load(open(BF, 'rb'))
else:
    BASE = defaultdict(lambda: [0, 0])
    for f in sorted(CACHE.glob('fast5_*.pkl')):
        d = pickle.load(open(f, 'rb'))
        for s in d['RACES']:
            res = s.get('res') or {}; od = s.get('odds') or {}
            for typ, k in OK.items():
                if typ not in res: continue
                win, pay = res[typ]
                for c, o in (od.get(k) or {}).items():
                    if not o: continue
                    x = BASE[(typ, c[0], band(o))]; x[0] += 1; x[1] += pay if c == win else 0
        del d; print('base', f.name, flush=True)
    BASE = dict(BASE); pickle.dump(BASE, open(BF, 'wb'))
rows = pickle.load(open(CACHE / 'picks5.pkl', 'rb'))
W = defaultdict(list)
for x in rows: W[x[0]].append(x)
out = []
for who, L in W.items():
    n = len(L); back = sum(x[7] for x in L)
    O = [x for x in L if x[8]]
    exp_roi = sum(BASE.get((x[4], x[5][0], band(x[8])), [1, 0])[1] / max(1, BASE.get((x[4], x[5][0], band(x[8])), [1, 0])[0]) for x in O) / len(O) if O else None
    act_o = sum(x[7] for x in O) / len(O) if O else None
    E = [x for x in L if x[9]]; NE = [x for x in O if not x[9]]
    cells = defaultdict(lambda: [0, 0])
    for x in O:
        c = cells[(x[4], '頭' + x[5][0] if x[4] != '2連複' else '1あり' if '1' in x[5] else '1なし', band(x[8]))]; c[0] += 1; c[1] += x[7]
    top = sorted(cells.items(), key=lambda kv: -kv[1][0])[:6]
    out.append({'who': who, 'pts': n, 'roi': round(back / n, 1), 'odds_pts': len(O),
                'roi_odds': round(act_o, 1) if act_o is not None else None,
                'base_roi': round(exp_roi, 1) if exp_roi is not None else None,
                'edge': {'pts': len(E), 'roi': round(sum(x[7] for x in E) / len(E), 1) if E else None},
                'not_edge': {'pts': len(NE), 'roi': round(sum(x[7] for x in NE) / len(NE), 1) if NE else None},
                'head1': round(sum(1 for x in L if x[4] != '2連複' and x[5][0] == '1') / max(1, sum(1 for x in L if x[4] != '2連複')) * 100),
                'cells': [(f'{k[0]} {k[1]} 〜{k[2]}倍', v[0], round(v[1] / v[0], 1)) for k, v in top]})
out.sort(key=lambda x: -x['roi'])
(ROOT / 'factor5.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
for x in out: print(json.dumps(x, ensure_ascii=False))
