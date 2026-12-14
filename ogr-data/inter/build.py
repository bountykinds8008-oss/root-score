import sys, pickle, glob
sys.path.insert(0, '.')
import kfile, fan
from pathlib import Path
from collections import defaultdict
FAN = {}
for f in sorted(Path('official/fan').glob('fan*.txt')):
    FAN[f.stem[3:]] = {x['toban']: (x['branch'], x['cls']) for x in fan.load(f)}
def term_fan(d):  # d=YYYYMMDD
    y, m = int(d[2:4]), int(d[4:6])
    return f'{y-1:02d}10' if m <= 6 else f'{y:02d}04'
rows = []
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    fm = FAN.get(term_fan(d), {})
    for r in rs:
        B = r['boats']
        if len(B) != 6: continue
        boats = []
        ok = True
        for b, x in B.items():
            p = int(x['pos']) if x['pos'].isdigit() else 9
            br, cl = fm.get(x['toban'], (None, None))
            boats.append(dict(b=int(b), c=x['course'], t=x['toban'], pos=p, br=br, cl=cl, st=x['st']))
        cs = sorted(x['c'] for x in boats)
        if cs != [1,2,3,4,5,6]: continue
        if not any(x['pos'] == 1 for x in boats): continue
        rows.append(dict(d=d, j=r['j'], r=r['r'], boats=sorted(boats, key=lambda x: x['c'])))
print(len(rows))
pickle.dump(rows, open('/home/claude/work/races.pkl', 'wb'))
