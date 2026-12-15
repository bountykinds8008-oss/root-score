# Takuさんの案（12/16）：2・3コースの選手が「差しの人」か「まくりの人」かで、勝った時に1号艇が残るか（2-1・3-1）が変わる。知らない人の分のズレがあるか
# 型は 2021/11〜2023/12 の公式成績（K）の決まり手で決める（その選手が2コース／3コースで1着になった時の決まり手）
#   差し型：差し（3コースは差し＋まくり差し）が80%以上、まくり型：まくり（2コースはまくり＋まくり差し）が60%以上、1着5本以上
# 確かめは 2024/1/30〜2026/7/9 の締切オッズ（2連単）。1〜3コースが枠どおりのレースだけ
#   ・その艇が1着の時に1号艇が2着の割合（実際 と 2連単オッズから見た見込み）
#   ・2連単「2-1」「2-1以外の2頭」を100円ずつ買ったときの回収率
# 使い方：python3 style2.py <ogr-history を展開したフォルダ>
import json, gzip, sys, re
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
YEAR = len(sys.argv) > 2
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
def kim(path):
    out = {}; j = rn = None
    for l in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', l)
        if m: rn = int(m.group(1)); continue
        if '着 艇 登番' in l and j and rn: out[(j, rn)] = l.split('ﾚｰｽﾀｲﾑ')[-1].strip()
    return out
W = defaultdict(lambda: defaultdict(int)); TEST = []
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f); km = kim(f)
    except Exception: continue
    for r in rs:
        B = r['boats']
        if len(B) != 6: continue
        k = km.get((r['j'], r['r']), '')
        if d <= '20231231':
            for b, x in B.items():
                if x['pos'] == '01' and x['course'] in (2, 3):
                    kk = 'まくり差し' if k.startswith('まくり差') else 'まくり' if k.startswith('まくり') else '差し' if k.startswith('差し') else 'その他'
                    W[(x['toban'], x['course'])][kk] += 1
        elif d >= '20240130' and all(B[b]['course'] == int(b) for b in '123'):
            TEST.append((d, r['j'], r['r'], {b: x['toban'] for b, x in B.items()}, {b: x['pos'] for b, x in B.items()}, k))
def typ(t, c):
    a = W.get((t, c)); n = sum(a.values()) if a else 0
    if n < 5: return None
    sa = a['差し'] + (a['まくり差し'] if c == 3 else 0); ma = a['まくり'] + (a['まくり差し'] if c == 2 else 0)
    if sa / n >= 0.8: return '差し型'
    if ma / n >= 0.6: return 'まくり型'
    return 'どちらも'
OD = {}
def race(d, j, rn):
    if d not in OD:
        OD.clear(); fo = H / 'raw' / d[:4] / f'{d}.json.gz'
        OD[d] = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(fo))['races']} if fo.exists() else {}
    return OD[d].get((j, rn))
G = defaultdict(lambda: [0, 0, 0.0, 0, 0.0, 0, 0, 0, 0])   # その艇の1着数, そのうち1号艇2着, 見込みの合計(1着時の1号艇2着), レース数, 1着見込み合計, 「X-1」払戻, 「X-1以外」点数, 同払戻, 「X-1」点数
for d, j, rn, T, P, k in TEST:
    r = race(d, j, rn)
    if not r: continue
    ex = r.get('ex') or {}; res = (r.get('res') or {}).get('2連単')
    if len([v for v in ex.values() if v]) < 30 or not res: continue
    q = {kk: 1 / v for kk, v in ex.items() if v}; s = sum(q.values()); q = {kk: v / s for kk, v in q.items()}
    for b in '23':
        ty = typ(T[b], int(b)) or '型なし（1着5本未満）'
        key = (f'{b}号艇', ty, d[:4]) if YEAR else (f'{b}号艇', ty)
        pw = sum(v for kk, v in q.items() if kk[0] == b); p1 = q.get(f'{b}-1', 0)
        a = G[key]; a[3] += 1; a[4] += pw
        if P[b] == '01':
            a[0] += 1; a[1] += P['1'] == '02'
        a[2] += p1 / pw if P[b] == '01' and pw else 0
        # 舟券
        if ex.get(f'{b}-1'): a[8] += 1; a[5] += res[1] if res[0] == f'{b}-1' else 0
        for x in '3456' if b == '2' else '2456':
            if ex.get(f'{b}-{x}') and ex[f'{b}-{x}'] <= 150: a[6] += 1; a[7] += res[1] if res[0] == f'{b}-{x}' else 0
print('2・3コースの選手の型（2021/11〜2023/12の決まり手）で、2024〜2026に その艇が勝った時 1号艇が2着に残るか')
for k in sorted(G):
    n1, s1, e1, nr, pw, p_x1, n_o, p_o, n_x1 = G[k]
    if n1 < 30: continue
    print(f"{' '.join(k)}: {nr}R 1着{n1}回（実際÷見立て {n1/pw:.2f}）  勝った時の1号艇2着 実際{s1/n1*100:.1f}%・見込み{e1/n1*100:.1f}%（{s1/e1:.2f}倍）  "
          f"2連単 {k[0][0]}-1 回収率{p_x1/(n_x1*100)*100:.0f}%（{n_x1}点）  {k[0][0]}-(1以外) 回収率{p_o/(n_o*100)*100:.0f}%")
from collections import Counter
print('型の人数', Counter(typ(t, c) for (t, c) in W if typ(t, c)))
