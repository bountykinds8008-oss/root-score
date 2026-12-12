# 2連複のズレ：2連複 a=b が、2連単 a-b と b-a を合わせた倍率より高いとき、2連複を買う
import json
from pathlib import Path
RULES = {
  '+50%以上・150倍まで': lambda a, b, g, qo: qo <= 150,
  '+50%以上・1号艇を含む・150倍まで': lambda a, b, g, qo: '1' in (a, b) and qo <= 150,
  '+50%以上・20倍まで': lambda a, b, g, qo: qo <= 20,
  '+50%以上・1号艇を含む・20倍まで': lambda a, b, g, qo: '1' in (a, b) and qo <= 20,
  '+50%以上・6号艇を含まない・20倍まで': lambda a, b, g, qo: '6' not in (a, b) and qo <= 20,
  '+50%以上・1号艇を含む・6号艇を含まない・50倍まで': lambda a, b, g, qo: '1' in (a, b) and '6' not in (a, b) and qo <= 50,
}
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = {k: [0, 0, 0] for k in RULES}
    for f in sorted(Path(__file__).resolve().parent.joinpath('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('ex'): continue
            ex, qu, wq = r['ex'], r.get('qu') or {}, r['res'].get('2連複')
            for k2, qo in qu.items():
                a, b = k2.split('=')
                e1, e2 = ex.get(f'{a}-{b}'), ex.get(f'{b}-{a}')
                if not e1 or not e2: continue
                g = qo * (1 / e1 + 1 / e2)
                if g < 1.5: continue
                p = wq[1] if wq and set(wq[0].split('=')) == {a, b} else 0
                for k, fn in RULES.items():
                    if fn(a, b, g, qo): S[k][0] += 1; S[k][1] += p > 0; S[k][2] += p
    print(name)
    for k, (n, h, bk) in S.items(): print(f'  {k}: {n}点 的中{h} 回収率{bk/max(n,1):.1f}% 利益{bk-n*100:+,}円')
