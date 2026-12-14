# スタートの型（平均・ばらつき・スロー/ダッシュ・勝負どころ・F持ち）を5年分の公式成績で作り、①型が続くか ②STを予測できるか を見る（12/15 Takuさんの案）
# 出力：/tmp/claude-0/stfeat.pkl（レース・艇ごとの「そのレースより前だけで作った」スターの型）
import re, pickle, statistics as stt, datetime as dt, math
from pathlib import Path
from collections import defaultdict, deque
import kfile
NAME = {}
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]; j = None
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1)
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m', l)
        if m and j: NAME[(d, j, int(m.group(1)))] = m.group(2)
def big(n): return bool(re.search('準優|優勝|ドリーム|選抜', n))
H = defaultdict(deque)   # toban -> (date, course, st, F, big)
FEAT = {}; PAIRS = []    # 予測と実際
YEARLY = defaultdict(lambda: defaultdict(list))   # toban -> 年 -> [(course, st, big)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]; dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    try: rs = kfile.load(f)
    except Exception: continue
    today = []
    for r in rs:
        bigr = big(NAME.get((d, r['j'], r['r']), ''))
        for b, x in r['boats'].items():
            t = x['toban']; h = H[t]
            while h and (dd - h[0][0]).days > 400: h.popleft()
            ok = [z for z in h if not z[3] and z[2] is not None and z[2] > 0][-60:]
            slow = [z[2] for z in h if not z[3] and z[2] and z[2] > 0 and z[1] <= 3][-40:]
            dash = [z[2] for z in h if not z[3] and z[2] and z[2] > 0 and z[1] >= 4][-40:]
            bg = [z[2] for z in h if not z[3] and z[2] and z[2] > 0 and z[4]]
            nb = [z[2] for z in h if not z[3] and z[2] and z[2] > 0 and not z[4]][-60:]
            fr = any(z[3] for z in h if (dd - z[0]).days <= 120)
            if len(ok) >= 15:
                sts = [z[2] for z in ok]
                ft = dict(mean=stt.mean(sts), sd=stt.pstdev(sts), slow=stt.mean(slow) if len(slow) >= 8 else None, dash=stt.mean(dash) if len(dash) >= 8 else None,
                          clutch=(stt.mean(bg) - stt.mean(nb)) if len(bg) >= 5 and len(nb) >= 15 else None, F=fr)
                lane = int(b); ft['pred'] = (ft['slow'] if lane <= 3 else ft['dash']) or ft['mean']
                FEAT[(d, r['j'], r['r'], b)] = ft
                if x['st'] is not None and not x['F'] and x['st'] > 0: PAIRS.append((ft, lane, x['st'], bigr, x['course']))
            today.append((t, x, bigr))
    for t, x, bigr in today:
        H[t].append((dd, x['course'], x['st'], x['F'], bigr))
        if x['st'] is not None and not x['F'] and x['st'] > 0: YEARLY[t][dd.year].append((x['course'], x['st'], bigr))
pickle.dump(FEAT, open('/tmp/claude-0/stfeat.pkl', 'wb'))
print('レース×艇', len(FEAT), '予測と実際の組', len(PAIRS))
# ① 型が続くか：2022-23年と2024-25年で選手ごとの値の相関
def corr(a, b):
    ma, mb = stt.mean(a), stt.mean(b); sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / sa / sb
def trait(rows, kind):
    s = [st for c, st, bg in rows]
    if kind == 'mean': return stt.mean(s) if len(s) >= 40 else None
    if kind == 'sd': return stt.pstdev(s) if len(s) >= 40 else None
    if kind == 'dash-slow':
        a = [st for c, st, bg in rows if c >= 4]; b = [st for c, st, bg in rows if c <= 3]
        return stt.mean(a) - stt.mean(b) if len(a) >= 20 and len(b) >= 20 else None
    if kind == 'clutch':
        a = [st for c, st, bg in rows if bg]; b = [st for c, st, bg in rows if not bg]
        return stt.mean(a) - stt.mean(b) if len(a) >= 10 and len(b) >= 30 else None
print('① 型が年をまたいで続くか（選手ごとの値、2022-23年 と 2024-25年 の相関。1に近いほど本物の型）')
for kind, nm in (('mean', '平均ST'), ('sd', 'STのばらつき'), ('dash-slow', 'ダッシュとスローの差'), ('clutch', '勝負どころ（準優・優勝・選抜）での差')):
    a, b = [], []
    for t, Y in YEARLY.items():
        x = trait(Y[2022] + Y[2023], kind); y = trait(Y[2024] + Y[2025], kind)
        if x is not None and y is not None: a.append(x); b.append(y)
    print(f'  {nm}: {len(a)}人 相関 {corr(a, b):+.2f}')
# ② 予測：そのレースのSTを、型からどれだけ当てられるか
print('② そのレースのSTの予測（実際のSTとの相関）')
for nm, fn in (('平均STだけ', lambda ft, lane, bg: ft['mean']), ('スロー/ダッシュ別の平均', lambda ft, lane, bg: ft['pred']),
               ('＋勝負どころの差', lambda ft, lane, bg: ft['pred'] + (ft['clutch'] or 0) * (1 if bg else 0))):
    xs = [fn(ft, lane, bg) for ft, lane, st, bg, c in PAIRS]; ys = [st for ft, lane, st, bg, c in PAIRS]
    print(f'  {nm}: 相関 {corr(xs, ys):+.3f}')
fr = [st for ft, lane, st, bg, c in PAIRS if ft['F']]; nf = [st for ft, lane, st, bg, c in PAIRS if not ft['F']]
print(f'  F持ち（120日以内にF）の平均ST {stt.mean(fr):.3f}（{len(fr)}走）／ ほか {stt.mean(nf):.3f}（{len(nf)}走）')
