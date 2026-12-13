# モーター2連率（長い期間の評価）と、今節の機力（同じ場・同じモーターの直近6日の成績＋今日の展示・部品交換）のズレ
import json, re, datetime as dt
from pathlib import Path
from collections import defaultdict
import kfile
M = defaultdict(list)   # (jcd, motor) -> [(date, top2, 展示順位)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    jcd = None; cur = None; rows = []
    for line in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', line)
        if m: jcd = m.group(1); continue
        m = kfile.ROW.match(line)
        if m and jcd:
            pos, b, toban, _, mot, boat, ex, course, st = m.groups()
            rows.append((jcd, mot, pos, ex))
    # 展示順位はレース単位で出すのが手間なので、ここでは着順だけ使う
    for jcd, mot, pos, ex in rows:
        M[(jcd, mot)].append((d, pos.isdigit() and int(pos) <= 2))
def now_form(jcd, mot, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=6)).strftime('%Y%m%d')
    xs = [v for dd, v in M.get((jcd, mot), []) if d0 <= dd < d]
    return (sum(xs) / len(xs), len(xs)) if len(xs) >= 4 else (None, len(xs))
BIG = ('クランク', 'シリンダ', 'キャリボ', 'ピストン', 'リング', 'ギヤ', 'キャブ')
def motor_no(r, b):
    return None
# raw にはモーター番号が無いので、K の同じレースから取る
KR = {}
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]; jcd = None; rno = None
    for line in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', line)
        if m: jcd = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', line)
        if m and jcd and ('H1' in line or 'Ｈ' in line or 'm' in line): rno = int(m.group(1)); continue
        m = kfile.ROW.match(line)
        if m and jcd and rno: KR[(d, jcd, rno, m.group(2))] = m.group(5)
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261016': continue
    mon = '10/16〜11/15' if f.stem < '20261116' else '11/16〜12/10'
    bf = Path('before') / f.name
    BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex'): continue
        ex, tri, B, rs = r['ex'], r['tri'], r['b'], r['res']
        if not all(x in B for x in '123456') or not rs.get('2連単'): continue
        bi = BI.get((r['j'], r['r'])) or {}; exv = bi.get('ex') or {}
        rk = {b: i + 1 for i, b in enumerate(sorted(exv, key=exv.get))} if len(exv) == 6 else {}
        s = sum(1 / o for o in ex.values()); w2 = rs['2連単']
        for b in '123456':
            mot = KR.get((f.stem, r['j'], r['r'], b))
            if not mot: continue
            fm, n = now_form(r['j'], mot, f.stem)
            m2 = B[b]['m2'] or 0
            parts = (bi.get('parts') or {}).get(b, [])
            keys = []
            if m2 and m2 < 30 and fm is not None and fm >= 0.5: keys.append('モーター30%未満なのに今節2連対50%以上')
            if m2 >= 40 and fm is not None and fm < 0.2: keys.append('モーター40%以上なのに今節2連対20%未満')
            if m2 and m2 < 30 and any(any(w in p for w in BIG) for p in parts) and rk.get(b, 9) <= 2: keys.append('モーター30%未満・部品交換・展示2位以内')
            if m2 and m2 < 30 and rk.get(b, 9) <= 2: keys.append('モーター30%未満・展示2位以内')
            if not keys: continue
            mk1 = sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
            for k in keys:
                x = S[mon][k]; x[0] += mk1; x[1] += w2[0][0] == b; x[2] += 1
                for pair, eo in ex.items():
                    if b not in pair.split('-'): continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
for mon, D in S.items():
    print(mon)
    for k, (mk, w, n, c, bk) in sorted(D.items()):
        print(f'  {k}: {n}艇 1着 実際÷見立て {w/mk:.2f}' + (f' ／ その艇が入るズレ目 {c//100}点 回収率{bk/c*100:.0f}%' if c else ''))
