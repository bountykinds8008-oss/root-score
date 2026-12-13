# ⑦ フォーメーション重複：人気上位の艇だけでできた3連単（多くのフォーメーションに入る目）は買われすぎか
# ⑧ 人気薄の消去連鎖：1着人気が低い艇は、2着・3着でも消されすぎていないか
import json
from pathlib import Path
from collections import defaultdict
def band(o): return '〜20倍' if o <= 20 else '20〜50倍' if o <= 50 else '50〜150倍' if o <= 150 else '150倍〜'
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    R = defaultdict(lambda: [0, 0]); P = defaultdict(lambda: [0.0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            ex, tri, rs = r.get('ex'), r.get('tri'), r.get('res', {})
            if not ex or not tri or not rs.get('3連単'): continue
            w3 = rs['3連単']
            s1 = sum(1 / o for o in ex.values())
            win = {b: sum(1 / o for k, o in ex.items() if k[0] == b) / s1 for b in '123456'}
            rank = sorted(win, key=win.get, reverse=True)   # 1着人気の順
            top3, low2 = set(rank[:3]), set(rank[4:])
            s3 = sum(1 / o for o in tri.values())
            # ⑦ 3連単の回収率：人気上位3艇だけの目（コア）／それ以外、同じ倍率帯で比べる
            for k, o in tri.items():
                core = set(k.split('-')) == top3
                R[(('コア（人気上位3艇だけ）' if core else 'それ以外'), band(o))][0] += 100
                R[(('コア（人気上位3艇だけ）' if core else 'それ以外'), band(o))][1] += w3[1] if w3[0] == k else 0
            # ⑧ 人気薄2艇（1着人気5・6位）が2着・3着に来る確率：3連単の売れ方の見立て vs 実際
            fin = w3[0].split('-')
            for b in low2:
                p2 = sum(1 / o for k, o in tri.items() if k.split('-')[1] == b) / s3
                p3 = sum(1 / o for k, o in tri.items() if k.split('-')[2] == b) / s3
                p1 = sum(1 / o for k, o in tri.items() if k.split('-')[0] == b) / s3
                for pos, p in (('1着', p1), ('2着', p2), ('3着', p3)):
                    x = P[pos]; x[0] += p; x[1] += fin[['1着', '2着', '3着'].index(pos)] == b
    print(name)
    print('  ⑦ 3連単を全部買った回収率')
    for bd in ['〜20倍', '20〜50倍', '50〜150倍']:
        a, b_ = R[('コア（人気上位3艇だけ）', bd)], R[('それ以外', bd)]
        print(f'    {bd}: コア {a[1]/max(a[0],1)*100:.0f}%（{a[0]//100}点） ／ それ以外 {b_[1]/max(b_[0],1)*100:.0f}%')
    print('  ⑧ 1着人気5・6位の艇が その着に来る 実際÷見立て（3連単の売れ方）')
    print('    ' + '  '.join(f'{k} {v[1]/v[0]:.2f}' for k, v in P.items()))
