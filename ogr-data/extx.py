# 単勝・複勝・拡連複のズレの検証
# 3連単のオッズ（一番よく売れている券種）から、各艇の1着率・2着以内率・2艇が3着以内に入る率を出し、
# 実際のオッズとかけた値（期待値）が1を超える目を買ったらどうなるか。
import json
from collections import defaultdict
from itertools import permutations
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def probs(tri):
    inv = {k: 1 / o for k, o in tri.items() if o}
    s = sum(inv.values())
    return {k: v / s for k, v in inv.items()}

def run(lo, hi):
    raw = {}
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if lo <= f.stem <= hi:
            for r in json.loads(f.read_text())['races']: raw[(f.stem, r['j'], r['r'])] = r
    S = defaultdict(lambda: [0, 0, 0])
    for f in sorted((ROOT / 'ext').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for e in json.loads(f.read_text())['races']:
            r = raw.get((f.stem, e['j'], e['r']))
            if not r or len(r['tri']) < 100: continue
            p = probs(r['tri'])
            win, top2, pair3 = defaultdict(float), defaultdict(float), defaultdict(float)
            for k, v in p.items():
                a, b, c = k.split('-')
                win[a] += v; top2[a] += v; top2[b] += v
                for x, y in ((a, b), (a, c), (b, c)): pair3['='.join(sorted((x, y)))] += v
            pay = e.get('pay') or {}
            if not pay.get('tan'): continue   # 中止など
            ptan = {b: v for b, v in pay.get('tan', [])}
            pfuku = {b: v for b, v in pay.get('fuku', [])}
            pwide = {b: v for b, v in pay.get('wide', [])}
            for b, o in e['tan'].items():
                ev = o * win[b]
                for th in (1.2, 1.5, 2.0):
                    if ev >= th and o <= 50:
                        s = S[('単勝', th)]; s[0] += 1; s[1] += b in ptan; s[2] += ptan.get(b, 0)
            for b, (l, h) in e['fuku'].items():
                ev = l * top2[b]
                for th in (1.1, 1.2, 1.5):
                    if ev >= th:
                        s = S[('複勝（下限で計算）', th)]; s[0] += 1; s[1] += b in pfuku; s[2] += pfuku.get(b, 0)
            for k, (l, h) in e['wide'].items():
                for lbl, o in (('下限', l), ('真ん中', (l + h) / 2)):
                    ev = o * pair3[k]
                    for th in (1.1, 1.2, 1.5):
                        if ev >= th and l <= 50:
                            s = S[(f'拡連複（{lbl}で計算）', th)]; s[0] += 1; s[1] += k in pwide; s[2] += pwide.get(k, 0)
    return S

for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = run(lo, hi); print(name)
    for (t, th), (n, h, bk) in sorted(S.items()):
        print(f'  {t} 期待値{th}以上: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
