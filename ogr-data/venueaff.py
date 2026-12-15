# Takuさんの案（12/16）：選手と場の相性（スタートのしやすさ・水面・波）をデータにする
# 相性は 2021/11〜2023/12 の公式成績（K）だけで作り、2024/1/30〜2026/7/9 の締切オッズ（2連単）と比べる（未来の情報は使わない）
#   1着の相性＝その場での1着数 −（その選手の全場での枠別1着率から見込んだ1着数）を、出走数+20 で割る（少ない出走は0に寄せる）
#   スタートの相性＝その場の平均ST − その選手の全場の平均ST（Fは除く。マイナスならその場のほうが早い）
# 使い方：python3 venueaff.py <ogr-history を展開したフォルダ>
import json, gzip, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
TR = ('20211101', '20231231'); TE = ('20240130', '20260709')
ALLW = defaultdict(lambda: [0, 0]); VW = defaultdict(list); ALLS = defaultdict(list); VS = defaultdict(list)
TEST = []
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > TE[1]: break
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            t = x['toban']; w = x['pos'] == '01'; t2 = x['pos'] in ('01', '02')
            if TR[0] <= d <= TR[1]:
                a = ALLW[(t, b)]; a[0] += 1; a[1] += w
                VW[(t, r['j'])].append((b, w))
                if x['st'] is not None and x['st'] > 0 and not x['F']: ALLS[t].append(x['st']); VS[(t, r['j'])].append(x['st'])
            elif d >= TE[0]:
                TEST.append((d, r['j'], r['r'], b, t, w, t2))
def aff(t, j):
    xs = VW.get((t, j))
    if not xs or len(xs) < 10: return None
    exp = 0.0
    for b, w in xs:
        n, k = ALLW[(t, b)]; exp += k / n if n else 0
    return (sum(w for b, w in xs) - exp) / (len(xs) + 20), len(xs)
def staff(t, j):
    v = VS.get((t, j)); a = ALLS.get(t)
    if not v or len(v) < 10 or not a: return None
    return sum(v) / len(v) - sum(a) / len(a)
OD = {}
def odds(d, j, rn):
    if d not in OD:
        OD.clear(); fo = H / 'raw' / d[:4] / f'{d}.json.gz'
        OD[d] = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(fo))['races']} if fo.exists() else {}
    ex = (OD[d].get((j, rn)) or {}).get('ex') or {}
    if len([v for v in ex.values() if v]) < 30: return None
    q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
    return ({b: sum(v for k, v in q.items() if k[0] == b) for b in '123456'}, {b: sum(v for k, v in q.items() if b in k.split('-')) for b in '123456'})
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
for d, j, rn, b, t, w, t2 in TEST:
    o = odds(d, j, rn)
    if not o: continue
    a = aff(t, j); s = staff(t, j)
    grp = '1号艇' if b == '1' else '2〜6号艇'
    keys = []
    if a is None: keys.append('1着の相性：その場で10走未満')
    else:
        v = a[0]; keys.append('1着の相性：' + ('1:かなり苦手(-0.04以下)' if v <= -0.04 else '2:苦手(-0.04〜-0.015)' if v <= -0.015 else '3:ふつう' if v < 0.015 else '4:得意(+0.015〜0.04)' if v < 0.04 else '5:かなり得意(+0.04以上)'))
    if s is not None:
        keys.append('スタートの相性：' + ('1:その場で0.02秒以上早い' if s <= -0.02 else '3:その場で0.02秒以上遅い' if s >= 0.02 else '2:ほぼ同じ'))
    for k in keys:
        x = G[(k, grp)]; x[0] += 1; x[1] += o[0][b]; x[2] += w; x[3] += o[1][b]; x[4] += t2
for k in sorted(G):
    n, e1, w1, e2, w2 = G[k]
    print(' '.join(k), f'{n}人 1着 実際÷見立て {w1/e1:.2f}（見立て{e1:.0f}）  2着内 {w2/e2:.2f}')
# 相性そのものは続くのか（オッズと関係なく）：後の期間の1着 −（その選手の前の期間の枠別1着率）の平均
P = defaultdict(lambda: [0, 0.0])
for d, j, rn, b, t, w, t2 in TEST:
    a = aff(t, j); n, k = ALLW.get((t, b), (0, 0))
    if a is None or n < 20: continue
    v = a[0]; g = '1:かなり苦手' if v <= -0.04 else '2:苦手' if v <= -0.015 else '3:ふつう' if v < 0.015 else '4:得意' if v < 0.04 else '5:かなり得意'
    x = P[g]; x[0] += 1; x[1] += w - k / n
print('相性は続くか（後の期間の1着率 − 本人の枠別1着率、ポイント）')
for g in sorted(P): n, s = P[g]; print(f'  {g}: {n}人 {s/n*100:+.2f}pt')
