# 分け方が当たっているかの確認：10/10〜12/12にフライングをした選手の、フライング前と後の本番スタートの変化を、タイプ別に見る
import json, sys, glob
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kfile
ROOT = Path(__file__).resolve().parent
FS = json.loads((ROOT / 'racers' / 'fstyle.json').read_text())
seq = defaultdict(list)
for p in sorted(glob.glob(str(ROOT / 'official' / 'K' / 'K*.txt'))):
    d = Path(p).stem[1:]
    for r in kfile.load(p):
        for b in r['boats'].values():
            seq[b['toban']].append((d, r['j'], r['r'], b['st'], b['F'], b['pos']))
g = defaultdict(lambda: [[], []])
for t, s in seq.items():
    s.sort()
    fi = next((i for i, x in enumerate(s) if x[4]), None)
    if fi is None: continue
    before = [x[3] for x in s[:fi] if x[3] is not None and x[3] > 0]
    after = [x[3] for x in s[fi + 1:] if x[3] is not None and x[3] > 0]
    if len(before) >= 3 and len(after) >= 3:
        k = FS.get(t, {}).get('type', '過去にFなし')
        g[k][0].append(sum(before) / len(before)); g[k][1].append(sum(after) / len(after))
for k, (b, a) in g.items():
    print(f'{k}: {len(b)}人  F前の平均ST {sum(b)/len(b):.3f} → F後 {sum(a)/len(a):.3f}（{sum(a)/len(a)-sum(b)/len(b):+.3f}）')
