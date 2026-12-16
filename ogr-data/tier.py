import sys, json, pickle
from pathlib import Path
from collections import defaultdict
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
report2.pop_of = lambda t, d=None: RT.get((str(int(d[:4]) - 1), t)) if d else None
R0 = report2.load_racers(); rows = []; days = set()
for f in sorted(Path(sys.argv[1]).glob('fast5_*.pkl')):
    d = pickle.load(open(f, 'rb'))
    for s in d['RACES']:
        days.add(s['_d']); er = s.get('_er') or {}
        for t in report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())[0]:
            if t['type'] == '複勝': continue
            e = er.get(t['combo'][0]) if t['type'] == '2連単' else None
            rows.append((s['_d'], t['type'], t['ratio'], t['odds'], e, t['stake'], t['pay']))
    del d
pickle.dump((rows, len(days)), open(sys.argv[3], 'wb')); print('rows', len(rows), 'days', len(days))
