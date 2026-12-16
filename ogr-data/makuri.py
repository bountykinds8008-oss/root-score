# Takuさんの案（12/16夕）：5・6コースから「まくらない（まくりで勝ったことがない）」選手がいる。その選手が頭の目は差ししか無く、
# 5-6 のように外の艇を連れてくる目は、まくらない限り無いのでは？
# 型は前の期間の公式成績（K）の、5・6コースからの決まり手で決める。確かめは ogr-history の締切オッズ（2連単）で、見立て（オッズ）と実際を比べる
#   向き1：型 2021/11〜2023/12 → 確かめ 2024/1/30〜2026/7/9
#   向き2：型 2024/1〜2026/12 → 確かめ 2021/12〜2023/12（逆向き。型を作った期間より前で確かめる）
# 使い方：python3 makuri.py <ogr-history を展開したフォルダ>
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
        if '着 艇 登番' in l and j and rn: out[(j, rn)] = l.split('ﾚｰｽﾀｲﾑ')[-1].strip()
    return out
KR = []   # (日付, 場, R, 決まり手, {艇番: (コース, 登番, 着)})
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f); km = kimarite(f)
    except Exception: continue
    for r in rs: KR.append((d, r['j'], r['r'], km.get((r['j'], r['r']), ''), {b: (x['course'], x['toban'], x['pos']) for b, x in r['boats'].items()}))
TOB = {(d, j, int(rn)): {b: v[1] for b, v in B.items()} for d, j, rn, km, B in KR}
def types(lo, hi, MIN=40):
    P = defaultdict(lambda: defaultdict(int))
    for d, j, rn, km, B in KR:
        if not lo <= d <= hi: continue
        for b, (c, t, pos) in B.items():
            if c in (5, 6):
                p = P[t]; p['n'] += 1
                if pos == '01': p['win'] += 1; p[km] += 1
    T = {}
    for t, p in P.items():
        if p['n'] < MIN: continue
        if p['まくり'] == 0: T[t] = 'まくらない'
        elif p['まくり'] >= 2 and p['まくり'] >= p['win'] * 0.4: T[t] = 'まくる'
        else: T[t] = 'ふつう'
    return T, P
def test(T, lo, hi, label):
    S = defaultdict(lambda: [0, 0.0, 0, 0])   # 回数, 見立ての合計, 実際, 100円の払戻合計
    KM = defaultdict(lambda: defaultdict(int))
    for f in sorted(H.glob('raw/*/*.json.gz')):
        d = f.name[:8]
        if not lo <= d <= hi: continue
        for r in json.load(gzip.open(f))['races']:
            ex, res = r.get('ex') or {}, r.get('res') or {}
            if len([v for v in ex.values() if v]) < 30 or not res.get('2連単'): continue
            tb = TOB.get((d, r['j'], int(r['r'])))
            if not tb: continue
            q = {k: 1 / v for k, v in ex.items() if v}; z = sum(q.values()); P = {k: v / z for k, v in q.items()}
            win = res['2連単'][0]; pay = res['2連単'][1]
            for b in '56':
                ty = T.get(tb.get(b))
                if not ty: continue
                def add(name, keys):
                    x = S[(b, ty, name)]; x[0] += 1; x[1] += sum(P.get(k, 0) for k in keys); x[2] += win in keys
                    x[3] += sum(pay for k in keys if k == win) / max(1, len(keys))   # 該当の目を合わせて100円
                add('頭（1着）', [f'{b}-{y}' for y in '123456' if y != b])
                o = '6' if b == '5' else '5'
                add(f'{b}-{o}', [f'{b}-{o}'])
                add(f'{b}-内（1〜4）', [f'{b}-{y}' for y in '1234'])
                add(f'{o}-{b}', [f'{o}-{b}'])
                add('2着', [f'{y}-{b}' for y in '123456' if y != b])
    print(f'== {label}（確かめ {lo}〜{hi}）')
    for k in sorted(S):
        n, e, a, p = S[k]
        print(f'  {k[0]}号艇 {k[1]:5} {k[2]:10}: {n:6}レース 見立て{e:8.1f} 実際{a:5} 実際÷見立て {a / e:.2f}  100円の回収率 {p / n:.0f}%')
for lo, hi, tlo, thi, label in (('20211101', '20231231', '20240130', '20260709', '向き1'), ('20240101', '20261231', '20211215', '20231231', '向き2')):
    T, P = types(lo, hi)
    from collections import Counter
    print(label, '型の人数', Counter(T.values()))
    test(T, tlo, thi, label)
