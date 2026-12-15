# Takuさんの案（12/16）：エース・準エースモーターを引いた時の動き
# モーターの順位＝その日・その場の全出走のモーター2連率（出走表の値）を並べたときの順位（同じモーターが2回走っても1つに数えるため、値でまとめる）
# 2連率0（新モーターなど）は除く。確かめは 2024/1/30〜2026/7/9 の締切オッズ（2連単）で、1着・2着内の 実際÷見立て
# 使い方：python3 motor.py <ogr-history を展開したフォルダ>
import json, gzip, sys
from pathlib import Path
from collections import defaultdict
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import kfile
H = Path(sys.argv[1])
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
def add(k, e1, w, e2, t2):
    a = G[k]; a[0] += 1; a[1] += e1; a[2] += w; a[3] += e2; a[4] += t2
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not '20240130' <= d <= '20260709': continue
    kf = HERE / 'official/K' / f'K{d[2:]}.txt'
    if not kf.exists(): continue
    K = {(r['j'], r['r']): r for r in kfile.load(kf)}
    races = json.load(gzip.open(f))['races']
    # その場・その日のモーター2連率の一覧（値でまとめる）
    V = defaultdict(set)
    for r in races:
        for b, x in (r.get('b') or {}).items():
            if x.get('m2'): V[r['j']].add(x['m2'])
    for r in races:
        ex = r.get('ex') or {}; B = r.get('b') or {}; k = K.get((r['j'], int(r['r'])))
        if len([v for v in ex.values() if v]) < 30 or not k or len(k['boats']) != 6 or not all(b in B for b in '123456'): continue
        vs = sorted(V[r['j']], reverse=True)
        if len(vs) < 30: continue
        q = {kk: 1 / v for kk, v in ex.items() if v}; s = sum(q.values()); q = {kk: v / s for kk, v in q.items()}
        for b in '123456':
            m = B[b].get('m2')
            if not m: continue
            rk = vs.index(m) + 1
            cat = '1:エース（その日1位）' if rk == 1 else '2:準エース（2〜3位）' if rk <= 3 else '3:上位（4〜8位）' if rk <= 8 else '5:下位（下から8）' if rk > len(vs) - 8 else '4:中位'
            x = k['boats'][b]; w = x['pos'] == '01'; t2 = x['pos'] in ('01', '02')
            e1 = sum(v for kk, v in q.items() if kk[0] == b); e2 = sum(v for kk, v in q.items() if b in kk.split('-'))
            lg = '1号艇' if b == '1' else '2・3号艇' if b in '23' else '4〜6号艇'
            cls = 'A級' if B[b]['c'] in ('A1', 'A2') else 'B級'
            add(('枠', cat, lg), e1, w, e2, t2)
            add(('級', cat, cls), e1, w, e2, t2)
            add(('年', cat, d[:4]), e1, w, e2, t2)
for k in sorted(G):
    n, e1, w, e2, t2 = G[k]
    if n < 300: continue
    print(' '.join(k), f'{n}人 1着 実際÷見立て {w/e1:.2f}（見立て{e1:.0f}）  2着内 {t2/e2:.2f}')
