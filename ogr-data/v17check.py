import sys, json, pickle
from pathlib import Path
OG = Path('/home/claude/root-score/ogr-data'); sys.path.insert(0, str(OG))
import report2, fan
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
report2.pop_of = lambda t, d=None: RT.get((str(int(d[:4]) - 1), t)) if d else None   # 試験では「前の年」の表を使う（先の情報を使わない）
R0 = report2.load_racers()
PER = [(f.stem[6:], pickle.load(open(f, 'rb'))) for f in sorted(Path(sys.argv[1]).glob('fast5_*.pkl'))]
for v in (13, 14):
    report2.V10 = v; out = []; C = B = 0
    for name, d in PER:
        c = b = 0
        for s in d['RACES']:
            for t in report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())[0]:
                if t['type'] == '複勝': continue
                c += t['stake']; b += t['pay'] * t['stake'] // 100
        out.append(f'{name[:6]}:{b/c*100:.1f}'); C += c; B += b
    print(f'V10={v}: 回収率{B/C*100:.2f}% 買い{C:,} 利益{B-C:+,}  ' + ' '.join(out), flush=True)
