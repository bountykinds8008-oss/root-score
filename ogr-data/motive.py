# 得点率による目的の違い：予選最終日の予選レースで、その時点の得点率順位から「当確」「ボーダー」「圏外」に分け、市場の見立てと比べる
import json, re
from pathlib import Path
from collections import defaultdict
import kfile
PT = {1: 10, 2: 8, 3: 6, 4: 4, 5: 2, 6: 1}
races = []   # (date, jcd, meetkey, day, rno, kind, {toban: pos})
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    jcd = day = kind = rno = None; cur = None
    for line in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', line)
        if m: jcd = m.group(1); day = None; continue
        m = re.search(r'第\s*(\d+)日', line)
        if m and jcd and day is None: day = int(m.group(1)); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S+)', line)
        if m and jcd and ('H1' in line or 'Ｈ' in line or 'm' in line):
            cur = {'d': d, 'j': jcd, 'day': day, 'r': int(m.group(1)), 'kind': m.group(2), 'pos': {}}; races.append(cur); continue
        m = kfile.ROW.match(line)
        if m and cur is not None and cur['j'] == jcd:
            p = m.group(1); cur['pos'][m.group(3)] = int(p) if p.isdigit() else 0
import datetime as dt
def meet_start(d, day): return (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=(day or 1) - 1)).strftime('%Y%m%d')
M = defaultdict(list)
for r in races: M[(r['j'], meet_start(r['d'], r['day']))].append(r)
SIT = {}   # (date, jcd, rno, toban) -> 区分
for key, rs in M.items():
    days = sorted({r['day'] for r in rs})
    sday = [r['day'] for r in rs if '準優' in r['kind']]
    if not sday: continue
    last = min(sday) - 1
    if last not in days: continue
    pts = defaultdict(lambda: [0, 0])
    for r in sorted(rs, key=lambda x: (x['day'], x['r'])):
        if r['day'] >= last: continue
        if '予選' not in r['kind']: continue
        for t, p in r['pos'].items(): pts[t][0] += PT.get(p, 0); pts[t][1] += 1
    rate = {t: a / b for t, (a, b) in pts.items() if b}
    order = sorted(rate, key=rate.get, reverse=True)
    rk = {t: i + 1 for i, t in enumerate(order)}
    for r in rs:
        if r['day'] != last or '予選' not in r['kind']: continue
        for t in r['pos']:
            k = rk.get(t)
            if k is None: continue
            SIT[(r['d'], r['j'], r['r'], t)] = '当確（得点率5位以内）' if k <= 5 else 'ボーダー（14〜24位）' if 14 <= k <= 24 else '圏外（35位以下）' if k >= 35 else None
S = defaultdict(lambda: [0.0, 0.0, 0, 0, 0])
for f in sorted(Path('raw').glob('*.json')):
    for r in json.loads(f.read_text())['races']:
        if not r.get('ex') or not r.get('tri') or not r.get('t') or not r['res'].get('3連単'): continue
        ex, tri, T, w3 = r['ex'], r['tri'], r['t'], r['res']['3連単'][0].split('-')
        s1 = sum(1 / o for o in ex.values()); s3 = sum(1 / o for o in tri.values())
        for b in '123456':
            k = SIT.get((f.stem, r['j'], r['r'], T.get(b)))
            if not k: continue
            x = S[k]
            x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s1
            x[1] += sum(1 / o for kk, o in tri.items() if b in kk.split('-')) / s3
            x[2] += w3[0] == b; x[3] += b in w3; x[4] += 1
print('予選最終日の予選レース（10/10〜12/10）')
for k, (p1, p3, w1, t3, n) in S.items(): print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 3着以内 {t3/p3:.2f}（実際÷見立て）')
