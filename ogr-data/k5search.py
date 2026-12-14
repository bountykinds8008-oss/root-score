import pickle, itertools
from collections import defaultdict
R = pickle.load(open('/tmp/claude-0/k5.pkl', 'rb'))
def rtype(n):
    if '進入固定' in n: return '進入固定'
    if '優勝' in n and '準' not in n: return '優勝戦'
    if '準優' in n: return '準優'
    if 'ドリーム' in n or '選抜' in n: return '選抜'
    if '特選' in n or '特賞' in n: return '特選'
    if n.startswith('予選'): return '予選'
    if n.startswith('一般'): return '一般'
    return '企画'
S = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))   # cond -> year -> [n, 単勝払戻, 複勝払戻]
for x in R:
    y = x['d'].year
    if y < 2022: continue
    rn = x['r']; base = {'場': x['j'], 'R': '1R' if rn == 1 else '2-4R' if rn <= 4 else '5-8R' if rn <= 8 else '9-10R' if rn <= 10 else '11-12R',
                         '種類': rtype(x['name']), '風': '0-2' if x['wind'] <= 2 else '3-4' if x['wind'] <= 4 else '5+', '波': '0-2' if x['wave'] <= 2 else '3-5' if x['wave'] <= 5 else '6+', '女子戦': str(x['fem'])}
    for b, v in x['boats'].items():
        f = dict(base)
        f['級'] = v['cls']; f['展示順'] = str(v['exr']); f['勝率順'] = str(v['wrr'])
        f['調子'] = '-' if v['form'] is None else '<.25' if v['form'] < .25 else '.25-.4' if v['form'] < .4 else '.4-.55' if v['form'] < .55 else '.55+'
        f['枠の1着率'] = '-' if v['lanewin'] is None else '<.1' if v['lanewin'] < .1 else '.1-.3' if v['lanewin'] < .3 else '.3-.5' if v['lanewin'] < .5 else '.5-.7' if v['lanewin'] < .7 else '.7+'
        f['展示差'] = '-' if v['exgap'] is None else '0' if v['exgap'] == 0 else '≤.03' if v['exgap'] <= .03 else '≤.06' if v['exgap'] <= .06 else '>.06'
        f['1号艇の級'] = x['boats']['1']['cls'] if '1' in x['boats'] else '?'
        tan = x['tan'].get(b, 0); fuku = x['fuku'].get(b, 0)
        items = sorted(f.items())
        for k in [()] + [(a,) for a in items] + list(itertools.combinations(items, 2)):
            a = S[(b,) + k][y]; a[0] += 1; a[1] += tan; a[2] += fuku
pickle.dump({k: dict(v) for k, v in S.items()}, open('/tmp/claude-0/k5S2.pkl', 'wb'))
YS = [2022, 2023, 2024, 2025, 2026]
for bet, i in (('単勝', 1), ('複勝', 2)):
    print('==', bet, '：5年中4年以上で回収率100%以上、5年合計105%以上、各年150回以上')
    out = []
    for k, v in S.items():
        if not all(v.get(y, [0])[0] >= 150 for y in YS): continue
        r = [v[y][i] / v[y][0] for y in YS]; n = sum(v[y][0] for y in YS); tot = sum(v[y][i] for y in YS) / n
        if sum(x >= 100 for x in r) >= 4 and tot >= 105: out.append((sum(v[y][i] for y in YS) - n * 100, k, r, n, tot))
    out.sort(reverse=True)
    print('  見つかった数', len(out))
    for p, k, r, n, tot in out[:25]:
        print(f"  {k[0]}号艇 " + ' かつ '.join(f'{a}={b}' for a, b in k[1:]) + f": {n}回 合計{tot:.0f}% 利益{p:+,} 年ごと " + ' '.join(f'{x:.0f}' for x in r))
    base = S[(('1',))] if False else None
for b in '123456':
    v = S[(b,)]; print(f'参考 {b}号艇の単勝を毎回: ' + ' '.join(f'{y}:{v[y][1]/v[y][0]:.0f}%' for y in YS) + '  複勝: ' + ' '.join(f'{v[y][2]/v[y][0]:.0f}%' for y in YS))
