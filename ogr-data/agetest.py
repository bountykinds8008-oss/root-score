# Takuさんの案（12/16朝）：年齢（筋力が落ちると攻めなくなる・名前で売れる）と、若手の急成長（B2→A級が早い子）
# 選手の年齢・期別の勝率は公式「レーサー期別成績」（official/fan、fan.py）。レース日より前に締まった期の成績だけ使う（未来の情報は使わない）
# 確かめは 2024/1/30〜2026/7/9 の締切オッズ（2連単）で、1着・2着内の 実際÷見立て
# 使い方：python3 agetest.py <ogr-history を展開したフォルダ>
import json, gzip, sys, datetime as dt
from pathlib import Path
from collections import defaultdict
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import kfile, fan
H = Path(sys.argv[1])
TERMS = []   # (期の終わり, {登番: 行})
for f in sorted((HERE / 'official/fan').glob('fan*.txt')):
    rs = fan.load(f)
    if rs: TERMS.append((max(r['to'] for r in rs if r['to']), {r['toban']: r for r in rs}))
TERMS.sort(key=lambda x: x[0])
def birth(r):
    b = r.get('birth') or ''
    if len(b) != 6 or not b.isdigit(): return None
    y = int(b[:2]) + (1925 if r.get('era') == 'S' else 1988 if r.get('era') == 'H' else 0)
    try: return dt.date(y, int(b[2:4]), int(b[4:6]))
    except ValueError: return None
def info(t, d):
    # レース日 d より前に締まった、いちばん新しい期と1つ前の期
    past = [T for e, T in TERMS if e < d]
    if not past: return None
    cur = past[-1].get(t); prev = past[-2].get(t) if len(past) >= 2 else None
    if not cur: return None
    bd = birth(cur); dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    age = (dd - bd).days / 365.25 if bd else None
    trend = (cur['win'] - prev['win']) if prev and cur.get('win') is not None and prev.get('win') is not None and (prev.get('runs') or 0) >= 20 else None
    return age, trend, cur
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
def add(k, e1, w, e2, t2):
    a = G[k]; a[0] += 1; a[1] += e1; a[2] += w; a[3] += e2; a[4] += t2
for f in sorted((HERE / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if not '20240130' <= d <= '20260709': continue
    of = H / 'raw' / d[:4] / f'{d}.json.gz'
    if not of.exists(): continue
    O = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(of))['races']}
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        o = O.get((r['j'], r['r'])) or {}; ex = o.get('ex') or {}; B = o.get('b') or {}
        if len([v for v in ex.values() if v]) < 30 or len(r['boats']) != 6: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        for b, x in r['boats'].items():
            I = info(x['toban'], d)
            if not I or I[0] is None: continue
            age, trend, cur = I
            e1 = sum(v for k, v in q.items() if k[0] == b); e2 = sum(v for k, v in q.items() if b in k.split('-'))
            w = x['pos'] == '01'; t2 = x['pos'] in ('01', '02')
            lg = '1号艇' if b == '1' else '2・3号艇' if b in '23' else '4〜6号艇'
            ab = '〜24歳' if age < 25 else '25〜29歳' if age < 30 else '30〜39歳' if age < 40 else '40〜49歳' if age < 50 else '50〜54歳' if age < 55 else '55歳〜'
            cls = (B.get(b) or {}).get('c') or cur.get('cls') or ''
            add(('A 年齢', ab, lg), e1, w, e2, t2)
            if age >= 50: add(('B 50歳以上の級', 'A級' if cls.startswith('A') else 'B級', lg), e1, w, e2, t2)
            if age < 30: add(('B 30歳未満の級', 'A級' if cls.startswith('A') else 'B級', lg), e1, w, e2, t2)
            if trend is not None:
                tb = '1:前の期より勝率−1.0以上' if trend <= -1 else '2:−0.5〜−1.0' if trend <= -0.5 else '3:ほぼ同じ' if trend < 0.5 else '4:+0.5〜+1.0' if trend < 1 else '5:+1.0以上'
                yb = '30歳未満' if age < 30 else '50歳以上' if age >= 50 else '30〜49歳'
                add(('C 勝率の伸び', yb, tb), e1, w, e2, t2)
for k in sorted(G):
    n, e1, w, e2, t2 = G[k]
    if n < 300: continue
    print(' '.join(k), f'{n}人 1着{w/n*100:.1f}% 実際÷見立て {w/e1:.2f}（見立て{e1:.0f}）  2着内 {t2/e2:.2f}')
