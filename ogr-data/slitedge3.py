import sys, json, pickle, glob, ast
from pathlib import Path
from collections import defaultdict
OG = Path('/home/claude/root-score/ogr-data'); sys.path.insert(0, str(OG))
import report2
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
R0 = report2.load_racers()
d = pickle.load(open(sys.argv[1], 'rb'))
L = lambda v: v if isinstance(v, list) else (ast.literal_eval(v) if v else [])
SL = {}
for f in glob.glob(str(OG.parent / 'slit-data/days/*.json')):
    x = json.load(open(f))
    for r in x['recs']:
        if r.get('res') and r['res'].get('k'): SL[(x['hd'], r['k'])] = r
A = defaultdict(lambda: [0, 0, 0])
def add(nm, n, cost, back): x = A[nm]; x[0] += n; x[1] += cost; x[2] += back
for s in d['RACES']:
    sl = SL.get((s['_d'], f"{s['jcd']}-{s['r']}"))
    if not sl: continue
    are = sl['are'] > sl['kata']; base = L(sl['tA']) if are else L(sl['tK']); res = sl['res']
    if not base: continue
    ts = report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())[0]
    ts = [t for t in ts if t['type'] in ('2連単', '2連複')]
    side = '荒れ' if are else '堅い'
    hit = res['pay'] if res['k'] in base else 0
    add(f'{side}：今のSLIT（全部のレース）', 1, 100 * len(base), hit)
    add(f'{side}：今のSLIT（エッジの買い目があるレースだけ）' if ts else f'{side}：今のSLIT（エッジの買い目が無いレース）', 1, 100 * len(base), hit)
    if ts:
        # エッジの2連単 a-b を、3連単 a-b-x（SLITの目の中で3着を選ぶ）に広げる
        ex2 = [t['combo'] for t in ts if t['type'] == '2連単']
        ext = [k for k in base if k[:3] in ex2]
        if ext: add(f'{side}：SLITの目のうち、1・2着がエッジの2連単と同じ目', 1, 100 * len(ext), res['pay'] if res['k'] in ext else 0)
        c = sum(t['stake'] for t in ts); b = sum(t['pay'] * t['stake'] // 100 for t in ts)
        add(f'{side}：そのレースのエッジの買い目（S・A）', 1, c, b)
for k in sorted(A):
    n, c, b = A[k]; print(f'  {k}: {n}レース 回収率{b / c * 100:.1f}%' if c else k)
