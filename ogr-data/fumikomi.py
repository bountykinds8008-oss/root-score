# 展示STより本番で踏み込む選手（本番ST−展示STがマイナス）と、その逆の選手が隣り合ったとき
import json, re, statistics as stt
from pathlib import Path
from collections import defaultdict
import kfile
def stv(s):
    if not s: return None
    s = s.strip()
    m = re.match(r'^(F)?\.?(\d\d)$', s.replace('F.', 'F').replace('.', ''))
    try:
        v = float('0.' + re.sub(r'[^\d]', '', s)[-2:])
        return -v if s.startswith('F') else v
    except Exception: return None
# 本番ST（K）
KS = {}
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['st'] is not None and not x['F']: KS[(d, r['j'], r['r'], b)] = (x['toban'], x['st'])
# 展示ST（before）と組み合わせて、選手ごとの「本番−展示」の差の履歴
HIST = defaultdict(list)
BEF = {}
for f in sorted(Path('before').glob('*.json')):
    d = f.stem
    for x in json.loads(f.read_text())['races']:
        BEF[(d, x['j'], x['r'])] = x
        for b, s in (x.get('st') or {}).items():
            e = stv(s); k = KS.get((d, x['j'], x['r'], b))
            if e is None or e <= 0 or not k: continue
            HIST[k[0]].append((d, k[1] - e))
ALLM = sorted(stt.mean([v for _, v in xs][-20:]) for xs in HIST.values() if len(xs) >= 8)
Q = (ALLM[len(ALLM) // 3], ALLM[2 * len(ALLM) // 3])
print('本番−展示の区切り（全体の3分の1ずつ）', [round(q, 3) for q in Q])
def typ(t, d):
    xs = [v for dd, v in HIST.get(t, []) if dd < d][-20:]
    if len(xs) < 8: return None
    m = stt.mean(xs)
    return '踏み込む' if m <= Q[0] else '控える' if m >= Q[1] else '普通'
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    h = '11月' if f.stem < '20261201' else '12月(1〜10日)'
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
        if not all(x in B for x in '123456'): continue
        s = sum(1 / o for o in ex.values())
        ty = {b: typ(T.get(b), f.stem) for b in '123456'}
        for b in '23456':
            me, inn = ty[b], ty[str(int(b) - 1)]
            if me is None or inn is None: continue
            pos = '2〜3号艇' if b in '23' else '4〜6号艇'
            keys = [f'{pos}：自分{me}×内側{inn}']
            for k in keys:
                x = S[h][k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s; x[1] += w2[0][0] == b; x[2] += 1
                for pair, eo in ex.items():
                    if pair[0] != b: continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
print('型の数', {k: sum(1 for t in HIST if typ(t, '20261211') == k) for k in ['踏み込む', '普通', '控える']})
for h, D in S.items():
    print(h)
    for k, (mk, w, n, c, bk) in sorted(D.items()):
        if n >= 100: print(f'  {k}: {n}艇 1着 実際÷見立て {w/mk:.2f}' + (f' ／ 頭のズレ目 {c//100}点 {bk/c*100:.0f}%' if c else ''))
