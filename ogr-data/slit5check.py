import sys, json, pickle
from pathlib import Path
from collections import defaultdict
OG = Path('/home/claude/root-score/ogr-data'); sys.path.insert(0, str(OG))
import report2, fan, slitproxy
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
SEX = {}
for f in sorted((OG / 'official/fan').glob('fan*.txt')):
    for r in fan.load(f): SEX[r['toban']] = '女' if r.get('sex') == 2 else '男'
Y = json.load(open(sys.argv[2])); K = 10; RT = {}
for y, d in Y.items():
    rs = {t: (x[4] + K) / (x[3] + K) for t, x in d.items() if x[0] >= 60}
    for sx in ('男', '女'):
        v = sorted(r for t, r in rs.items() if SEX.get(t) == sx)
        if v:
            lo = v[len(v) // 5]
            for t, r in rs.items():
                if SEX.get(t) == sx and r <= lo: RT[(y, t)] = 'p'
report2.pop_of = lambda t, d=None: RT.get((str(int(d[:4]) - 1), t)) if d else None
R0 = report2.load_racers()
A = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
for f in sorted(Path(sys.argv[1]).glob('fast5_*.pkl')):
    d = pickle.load(open(f, 'rb')); per = f.stem[6:12]
    for s in d['RACES']:
        are = slitproxy.verdict(s['odds']['tri'], 100, 30)
        if are is None: continue
        side = '荒れ' if are else '堅い'
        for t in report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())[0]:
            if t['type'] not in ('2連単', '2連複'): continue
            h1 = t['combo'][0] == '1' if t['type'] == '2連単' else True
            keys = ['全部（ボートエッジ）', f'{side} {t["type"]}' + (' 頭1号艇' if t['type'] == '2連単' and h1 else ' 頭1以外' if t['type'] == '2連単' else '')]
            if side == '荒れ' or (t['type'] == '2連単' and not h1): keys.append('SLITの形（堅い＝頭1以外の2連単／荒れ＝全部）')
            if (t['type'] == '2連単' and not h1) or (side == '荒れ' and t['type'] == '2連複'): keys.append('SLITの形2（頭1以外の2連単＋荒れの2連複）')
            for k in keys:
                x = A[k][per]; x[0] += 1; x[1] += t['stake']; x[2] += t['pay'] * t['stake'] // 100
    del d
for k in sorted(A):
    c = sum(v[1] for v in A[k].values()); b = sum(v[2] for v in A[k].values()); n = sum(v[0] for v in A[k].values())
    print(f'{k}: {n}点 回収率{b / c * 100:.1f}%  期間ごと ' + ' '.join(f'{p}:{v[2] / v[1] * 100:.0f}' for p, v in sorted(A[k].items())), flush=True)
