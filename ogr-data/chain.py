# 展開による着順の連動：1着艇ごとに、2着がどの艇か（実際）と、2連単の売れ方から見た見立てを比べる
import json, re
from pathlib import Path
from collections import defaultdict
import kfile
# 決まり手（K）：1着艇の枠ごとに、決まり手の割合と、その時の2着の枠
KM = defaultdict(lambda: defaultdict(int))
for f in sorted(Path('official/K').glob('K*.txt')):
    km = None; first = None
    for line in f.read_text(encoding='utf-8').splitlines():
        m = re.search(r'ﾚｰｽﾀｲﾑ\s+(\S+)', line)
        if m: km = m.group(1); first = None; continue
        m = kfile.ROW.match(line)
        if m and km:
            pos, b = m.group(1), m.group(2)
            if pos == '01': first = b
            elif pos == '02' and first: KM[(first, km)][b] += 1; km = None
print('決まり手ごとの2着（10/10〜12/12、上位）')
for (a, km), d in sorted(KM.items(), key=lambda x: -sum(x[1].values()))[:10]:
    n = sum(d.values()); print(f'  {a}号艇の{km}（{n}回）: ' + ' '.join(f'{b}号艇{d[b]/n*100:.0f}%' for b in sorted(d, key=d.get, reverse=True)[:4]))
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    P = defaultdict(lambda: [0.0, 0, 0, 0])   # (a,b): 見立ての条件付き確率の和, 実際, 回数(aが1着), ROI用
    R = defaultdict(lambda: [0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            ex, rs = r.get('ex'), r.get('res', {})
            if not ex or not rs.get('2連単'): continue
            w = rs['2連単']
            for a in '123456':
                if w[0][0] != a: continue
                tot = sum(1 / o for k, o in ex.items() if k[0] == a)
                for b in '123456':
                    if b == a or f'{a}-{b}' not in ex: continue
                    x = P[(a, b)]; x[0] += (1 / ex[f'{a}-{b}']) / tot; x[1] += w[0] == f'{a}-{b}'; x[2] += 1
            for k, o in ex.items():
                if o <= 50: R[k][0] += 100; R[k][1] += w[1] if w[0] == k else 0
    print(name, '（aが1着のとき、2着がbになる 実際÷見立て ／ 2連単 a-b を50倍以下で全部買った回収率）')
    for a in '1234':
        print('  ' + a + '着: ' + '  '.join(f'{a}-{b} {P[(a,b)][1]/P[(a,b)][0]:.2f}/{R[f"{a}-{b}"][1]/max(R[f"{a}-{b}"][0],1)*100:.0f}%' for b in '123456' if b != a and P[(a, b)][0] > 0))
