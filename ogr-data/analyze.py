# シミュレーション結果の集計：基準（+15%〜+100%）・券種・オッズ帯ごとの的中率と回収率
import json, sys
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
days = sorted((ROOT / 'days').glob('*.json'))
bets = []
nr = 0
for f in days:
    d = json.loads(f.read_text(encoding='utf-8'))
    nr += len(d['races'])
    for r in d['races']:
        for b in r['bets']: bets.append(b)
def agg(xs):
    n = len(xs); hit = sum(1 for b in xs if b['pay']); back = sum(b['pay'] for b in xs)
    return n, hit, back
def line(label, xs):
    n, hit, back = agg(xs)
    if not n: return f'{label}: なし'
    return f'{label}: {n}点 的中{hit}（{hit/n*100:.1f}%） 投資{n*100:,}円 払戻{back:,}円 回収率{back/(n*100)*100:.1f}%'
print(f'期間 {days[0].stem}〜{days[-1].stem} {len(days)}日 {nr}レース')
for th in [1.15, 1.2, 1.3, 1.5, 2.0]:
    print(line(f'+{round((th-1)*100)}%以上・150倍以下', [b for b in bets if b['r'] >= th and b['o'] <= 150]))
print('--- +50%以上 券種別（150倍以下）')
for t in ['2連単', '2連複', '3連複', '3連単']:
    print(line(t, [b for b in bets if b['r'] >= 1.5 and b['o'] <= 150 and b['t'] == t]))
print('--- +50%以上 オッズ帯別')
for lo, hi in [(0, 10), (10, 30), (30, 60), (60, 150), (150, 1e9)]:
    print(line(f'{lo}〜{hi if hi < 1e9 else ""}倍', [b for b in bets if b['r'] >= 1.5 and lo <= b['o'] < hi]))
print('--- 券種×基準（150倍以下）')
for t in ['2連単', '2連複', '3連複', '3連単']:
    for th in [1.15, 1.3, 1.5, 2.0]:
        print(line(f'{t} +{round((th-1)*100)}%', [b for b in bets if b['r'] >= th and b['o'] <= 150 and b['t'] == t]))
