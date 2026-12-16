import sys, json, pickle
from pathlib import Path
OG = Path('/home/claude/root-score/ogr-data'); sys.path.insert(0, str(OG))
import report2
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
R0 = report2.load_racers()
PER = [(f.stem[6:], *(lambda d: (d['RACES'], d['RM']))(pickle.load(open(f, 'rb')))) for f in sorted(Path(sys.argv[1]).glob('fast5_*.pkl'))]
for v in (12, 13):
    report2.V10 = v; out = []
    C = B = 0
    for name, RACES, RM in PER:
        c = b = 0
        for s in RACES:
            for t in report2.tickets(s, RM.get(s['_d'][:6], R0), frozenset())[0]:
                if t['type'] == '複勝': continue
                c += t['stake']; b += t['pay'] * t['stake'] // 100
        out.append(f'{name[:6]}:{b/c*100:.1f}'); C += c; B += b
    print(f'V10={v}: 回収率{B/C*100:.2f}% 買い{C:,} 利益{B-C:+,}  ' + ' '.join(out), flush=True)
