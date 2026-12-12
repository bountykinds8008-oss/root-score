# 「大きな整備をしたのに展示が悪い選手」は、1・2着から外した方がいいか
import json
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
MAJOR = ('クランク', 'シリンダ', 'キャリボ', 'ピストン')
def flags(bf):
    ex = bf['ex']
    if len(ex) < 5: return {}
    srt = sorted(ex.values()); med = (srt[2] + srt[3]) / 2 if len(srt) == 6 else srt[len(srt) // 2]
    out = {}
    for b, t in ex.items():
        parts = bf['parts'].get(b, [])
        major = any(any(m in p for m in MAJOR) for p in parts)
        slow = t >= med + 0.04   # 展示タイムが真ん中より0.04秒以上遅い
        rank = 1 + sum(1 for v in ex.values() if v < t)
        out[b] = {'major': major, 'any': bool(parts), 'slow': slow, 'slow2': rank >= 5}
    return out
def heads(ex):
    p = defaultdict(float)
    for k, o in ex.items(): p[k[0]] += 1 / o
    s = sum(p.values()); return {k: v / s for k, v in p.items()}
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    BF = {}
    for f in (ROOT / 'before').glob('*.json'):
        if lo <= f.stem <= hi:
            for x in json.loads(f.read_text())['races']: BF[(f.stem, x['j'], x['r'])] = x
    C = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])   # 艇数, 市場の1着率, 実際の1着, 市場の2着内率, 実際の2着内
    G = defaultdict(lambda: [0, 0, 0])
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            bf = BF.get((f.stem, r['j'], r['r']))
            if not bf or not r.get('ex') or not r.get('b'): continue
            fl = flags(bf)
            if not fl: continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            if not w: continue
            hp = heads(ex)
            t2 = defaultdict(float); s2 = sum(1 / o for o in ex.values())
            for k, o in ex.items(): t2[k[0]] += 1 / o / s2; t2[k[2]] += 1 / o / s2
            for b, x in fl.items():
                lbl = '大整備＋展示悪い' if x['major'] and x['slow'] else '部品交換＋展示悪い' if x['any'] and x['slow'] else '展示悪いだけ' if x['slow'] else '大整備で展示普通以上' if x['major'] else 'その他'
                c = C[lbl]; c[0] += 1; c[1] += hp.get(b, 0); c[2] += w[0][0] == b; c[3] += t2.get(b, 0); c[4] += b in (w[0][0], w[0][2])
            # オッズの差の基本（2連単）に、このルールを足したら
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [tri.get(f'{a}-{b}-{y}') for y in '123456' if y not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if g < 1.5 or a == '6' or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w[0] == pair else 0
                bad = lambda y: fl.get(y, {}).get('major') and fl.get(y, {}).get('slow')
                bad2 = lambda y: fl.get(y, {}).get('any') and fl.get(y, {}).get('slow')
                for lbl, ok in [('今のまま', True), ('大整備＋展示悪いを1・2着から外す', not bad(a) and not bad(b)), ('部品交換＋展示悪いを1・2着から外す', not bad2(a) and not bad2(b)), ('展示悪い艇を頭から外す', not fl.get(a, {}).get('slow'))]:
                    if ok: x = G[lbl]; x[0] += 1; x[1] += p > 0; x[2] += p
    print(name)
    for k, (n, pm, a, pm2, a2) in sorted(C.items()):
        print(f'  {k}: {n}艇 1着 市場{pm/n*100:.1f}%→実際{a/n*100:.1f}%（{a/max(pm,1e-9):.2f}）  2着内 市場{pm2/n*100:.1f}%→実際{a2/n*100:.1f}%（{a2/max(pm2,1e-9):.2f}）')
    for k, (n, h, bk) in G.items(): print(f'  [2連単] {k}: {n}点 的中{h} 回収率{bk/max(n,1):.1f}% 利益{bk-n*100:+,}円')
