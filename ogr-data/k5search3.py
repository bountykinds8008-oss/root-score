import pickle, itertools
from collections import defaultdict
R = pickle.load(open('/tmp/claude-0/k5.pkl', 'rb')); X = pickle.load(open('/tmp/claude-0/k5b.pkl', 'rb'))
def rtype(n):
    if '進入固定' in n: return '進入固定'
    if '優勝' in n and '準' not in n: return '優勝戦'
    if '準優' in n: return '準優'
    if 'ドリーム' in n or '選抜' in n: return '選抜'
    if '特選' in n or '特賞' in n: return '特選'
    if n.startswith('予選'): return '予選'
    if n.startswith('一般'): return '一般'
    return '企画'
SEA = {12: '冬', 1: '冬', 2: '冬', 3: '春', 4: '春', 5: '春', 6: '夏', 7: '夏', 8: '夏', 9: '秋', 10: '秋', 11: '秋'}
S1 = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))   # 単勝・複勝
S2 = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))   # 2連単・2連複（目＋1条件）
for x in R:
    y = x['d'].year
    if y < 2022: continue
    e = X.get((x['d'], x['j'], x['r'])) or {}
    rn = x['r']; rt = rtype(x['name'])
    nd = '初日' if e.get('first') else '最終日' if e.get('last') else '中日'
    base = {'場': x['j'], '季節': SEA[x['d'].month], '節': nd, '種類': rt, '最終日の種類': (rt if nd == '最終日' else '-'),
            'R': '1R' if rn == 1 else '2-4R' if rn <= 4 else '5-8R' if rn <= 8 else '9-10R' if rn <= 10 else '11-12R',
            '風': '0-2' if x['wind'] <= 2 else '3-4' if x['wind'] <= 4 else '5+', '波': '0-2' if x['wave'] <= 2 else '3-5' if x['wave'] <= 5 else '6+',
            '1号艇の級': x['boats']['1']['cls'] if '1' in x['boats'] else '?'}
    b2 = list(base.items())
    for b, v in x['boats'].items():
        f = dict(base); f['級'] = v['cls']; f['展示順'] = str(v['exr'])
        f['調子'] = '-' if v['form'] is None else '<.25' if v['form'] < .25 else '.25-.4' if v['form'] < .4 else '.4-.55' if v['form'] < .55 else '.55+'
        tan = x['tan'].get(b, 0); fuku = x['fuku'].get(b, 0)
        items = sorted(f.items())
        for k in [(a,) for a in items] + list(itertools.combinations(items, 2)):
            if not any(a[0] in ('季節', '節', '最終日の種類') for a in k): continue   # 今回は新しい切り口を含むものだけ
            a = S1[(b,) + k][y]; a[0] += 1; a[1] += tan; a[2] += fuku
    t2 = e.get('t2'); q2 = e.get('q2')
    if not t2: continue
    for c in [f'{a}-{b}' for a in '123456' for b in '123456' if a != b]:
        p = t2[1] if t2[0] == c else 0
        pq = q2[1] if q2 and c[0] < c[2] and q2[0] == c else 0
        for kv in b2:
            a = S2[(c, kv)][y]; a[0] += 1; a[1] += p; a[2] += pq
YS = [2022, 2023, 2024, 2025, 2026]
def show(S, i, title, need):
    out = []
    for k, v in S.items():
        if not all(v.get(y, [0])[0] >= 150 for y in YS): continue
        r = [v[y][i] / v[y][0] for y in YS]; n = sum(v[y][0] for y in YS); tot = sum(v[y][i] for y in YS) / n
        if sum(x >= 100 for x in r) >= need and tot >= 105: out.append((sum(v[y][i] for y in YS) - n * 100, k, r, n, tot))
    out.sort(reverse=True); print('==', title, len(out))
    for p, k, r, n, tot in out[:8]: print(f'  {k}: {n}回 合計{tot:.0f}% 利益{p:+,} 年ごと ' + ' '.join(f'{x:.0f}' for x in r))
show(S1, 1, "単勝 3年以上", 3)
show(S1, 2, "複勝 3年以上", 3)
show(S2, 1, "2連単 3年以上", 3)
pass
