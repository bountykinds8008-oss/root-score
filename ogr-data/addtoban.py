# raw に登録番号（t）が無い日は、公式の競走成績（K）から足す
import json, re
from pathlib import Path
import kfile
n = 0
for f in sorted(Path('raw').glob('*.json')):
    d = json.loads(f.read_text())
    if all(r.get('t') for r in d['races']): continue
    kf = Path('official/K') / f'K{f.stem[2:]}.txt'
    if not kf.exists(): continue
    T = {}
    for r in kfile.load(kf): T[(r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}
    ch = False
    for r in d['races']:
        if not r.get('t') and (r['j'], r['r']) in T: r['t'] = T[(r['j'], r['r'])]; ch = True
    if ch: f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':'))); n += 1
print('登録番号を足した日', n)
