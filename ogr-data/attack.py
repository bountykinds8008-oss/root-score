# Takuさんの案（12/16）：攻めるけど失敗の多い選手が2〜5コースにいるとき、その内側の艇が残るか
# 攻めた＝スタートで内側の艇より0.03秒以上早い（レース中の位置は公式成績に無いので、スリットで前に出たことを攻めの目安にする）
# 型は 2021/11〜2023/12 の公式成績（K）で決め、2024/1/30〜2026/7/9 の締切オッズ（2連単）で確かめる。後半は前半の型をそのまま使う
# 使い方：python3 attack.py <ogr-history を展開したフォルダ>
import re, json, gzip, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
def kimarite(path):
    out = {}; j = None; rn = None
    for l in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', l)
        if m: rn = int(m.group(1)); continue
        if '着 艇 登番' in l and j and rn:
            out[(j, rn)] = l.split('ﾚｰｽﾀｲﾑ')[-1].strip()
    return out
RACES = []   # (日付, 場, R, 決まり手, {コース: (艇番, 登番, 着, ST)})
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f); km = kimarite(f)
    except Exception: continue
    for r in rs:
        C = {x['course']: (b, x['toban'], x['pos'], x['st']) for b, x in r['boats'].items()}
        if sorted(C) != [1, 2, 3, 4, 5, 6] or any(v[3] is None or v[3] < 0 for v in C.values()): continue
        RACES.append((d, r['j'], r['r'], km.get((r['j'], r['r']), ''), C))
print('レース', len(RACES))
TRAIN = lambda d: d <= '20231231'
# 前半で選手の型を決める（2〜5コースで攻めた回数・そのうち1着・着外）
P = defaultdict(lambda: [0, 0, 0, 0])   # 攻めた回数, 攻めて1着, 攻めて着外(4〜6着), 2〜5コースの出走
for d, j, rn, km, C in RACES:
    if not TRAIN(d): continue
    for c in range(2, 6):
        b, t, pos, st = C[c]; a = P[t]; a[3] += 1
        if st <= C[c - 1][3] - 0.03:
            a[0] += 1; a[1] += pos == '01'; a[2] += pos in ('04', '05', '06')
def typ(t):
    a = P.get(t)
    if not a or a[0] < 15: return None
    att = a[0] / a[3]; win = a[1] / a[0]; out = a[2] / a[0]
    if att < 0.25: return None                    # 攻める回数が少ない選手は対象外
    if win < 0.10 and out >= 0.55: return '失敗型'
    if win >= 0.25: return '成功型'
    return 'ふつう'
from collections import Counter
print('前半で決めた型（攻める選手のみ）', Counter(typ(t) for t in P if typ(t)))
# 後半：締切オッズと比べる
ODDS = {}
def odds(d, j, rn):
    if d not in ODDS:
        f = H / 'raw' / d[:4] / f'{d}.json.gz'
        ODDS.clear(); ODDS[d] = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(f))['races']} if f.exists() else {}
    r = ODDS[d].get((j, rn)); ex = (r or {}).get('ex') or {}
    if len([v for v in ex.values() if v]) < 30: return None
    q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
    win = {b: sum(v for k, v in q.items() if k[0] == b) for b in '123456'}
    top2 = {b: sum(v for k, v in q.items() if b in k.split('-')) for b in '123456'}
    return win, top2, r
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])   # 件数, 1着見立て, 1着, 2着内見立て, 2着内
B = defaultdict(lambda: [0, 0, 0])            # 2連単を100円均一で買ったら：点数, 払戻
def add(k, w, t2, pos):
    a = G[k]; a[0] += 1; a[1] += w; a[2] += pos == '01'; a[3] += t2; a[4] += pos in ('01', '02')
for d, j, rn, km, C in RACES:
    if TRAIN(d) or d < '20240130': continue
    o = odds(d, j, rn)
    if not o: continue
    win, top2, r = o; res = (r.get('res') or {}).get('2連単')
    for c in range(2, 6):
        ty = typ(C[c][1]) or 'その他（攻めない・回数不足）'
        cs = '2コース' if c == 2 else '3コース' if c == 3 else '4・5コース'
        me = C[c]; inn = C[c - 1]; one = C[1]
        add((ty, cs, 'その選手自身'), win[me[0]], top2[me[0]], me[2])
        add((ty, cs, '内側の隣の艇'), win[inn[0]], top2[inn[0]], inn[2])
        if c > 2: add((ty, cs, '1コースの艇'), win[one[0]], top2[one[0]], one[2])
        # 舟券：内側の隣の艇と1コースの艇（c>2）の2連単（裏表）、その選手を頭にしない
        if res and c > 2:
            for k in (f'{one[0]}-{inn[0]}', f'{inn[0]}-{one[0]}'):
                if k in r['ex'] and r['ex'][k]:
                    b = B[(ty, cs)]; b[0] += 1; b[1] += res[1] if res[0] == k else 0
for k in sorted(G):
    n, w, w1, t, t1 = G[k]
    print(' '.join(k), f'{n}回 1着 実際{w1/n*100:.1f}%・見立て{w/n*100:.1f}%（{w1/w:.2f}倍） 2着内 実際{t1/n*100:.1f}%・見立て{t/n*100:.1f}%（{t1/t:.2f}倍）')
print('舟券：1コースと内側の隣の艇の2連単（裏表）100円ずつ')
for k in sorted(B):
    n, p, _ = B[k]; print(' '.join(k), f'{n}点 回収率{p/(n*100)*100:.0f}%')
