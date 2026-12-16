# 選手1人ずつの「人気と実力のずれ」（12/16夜、タクゾーさんが最初に言った案：見た目や名前で人気が先に立つ選手と、売れないけど実力がある「影の実力者」。男女とも）
# 選手ごとに1年間の「実際の1着・2着内 ÷ 締切2連単オッズの見込み」を測り、次の年も同じ向きか（＝オッズが見落とし続けているか）を見る
# 使い方：python3 popbias5.py <ogr-history を展開したフォルダ>
import sys, json, gzip, glob
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile, fan
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
SEX = {}
for f in sorted((Path(__file__).parent / 'official/fan').glob('fan*.txt')):
    for r in fan.load(f): SEX[r['toban']] = '女' if r.get('sex') == 2 else '男'
TOB = {}
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs: TOB[(d, r['j'], int(r['r']))] = {b: x['toban'] for b, x in r['boats'].items()}
Y = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0, 0.0, 0]))   # 年 -> 登番 -> [走, 1着見込み, 1着, 2着内見込み, 2着内]
for f in sorted(H.glob('raw/*/*.json.gz')):
    d = f.name[:8]; y = d[:4]
    for r in json.load(gzip.open(f))['races']:
        ex, res = r.get('ex') or {}, r.get('res') or {}
        if len([v for v in ex.values() if v]) < 30 or not res.get('2連単'): continue
        tb = TOB.get((d, r['j'], int(r['r'])))
        if not tb: continue
        q = {k: 1 / v for k, v in ex.items() if v}; z = sum(q.values()); win = res['2連単'][0].split('-')
        for b in '123456':
            t = tb.get(b)
            if not t: continue
            x = Y[y][t]; x[0] += 1; x[1] += sum(v for k, v in q.items() if k[0] == b) / z; x[2] += win[0] == b
            x[3] += sum(v for k, v in q.items() if b in k.split('-')) / z; x[4] += b in win
K = 10   # 少ない走数の選手が極端に出ないよう、見込み10回分を1.00で足して縮める
def ratio(x, i): return (x[i + 1] + K) / (x[i] + K)
yrs = sorted(Y)
import os
if os.environ.get('POPOUT'):
    json.dump({y: {t: [x[0], round(x[1], 3), x[2], round(x[3], 3), x[4]] for t, x in Y[y].items()} for y in yrs}, open(os.environ['POPOUT'], 'w')); print('saved'); sys.exit()
print('前の年の「2着内 実際÷見込み」で選手を5つに分け、次の年の同じ選手の実際÷見込み（1着／2着内）')
for y0, y1 in zip(yrs, yrs[1:]):
    for sx in ('男', '女', '全員'):
        T = [(t, ratio(x, 3)) for t, x in Y[y0].items() if x[0] >= 60 and t in Y[y1] and Y[y1][t][0] >= 30 and (sx == '全員' or SEX.get(t) == sx)]
        if len(T) < 50: continue
        T.sort(key=lambda z: z[1]); n = len(T); out = []
        for qi, nm in enumerate(['人気先行（下位2割）', '少し人気先行', 'ふつう', '少し影の実力', '影の実力者（上位2割）']):
            grp = T[qi * n // 5:(qi + 1) * n // 5]
            s = [sum(Y[y1][t][i] for t, _ in grp) for i in range(5)]
            out.append(f'{nm} {s[2] / s[1]:.2f}／{s[4] / s[3]:.2f}')
        print(f'  {y0}→{y1} {sx}（{n}人）: ' + '  '.join(out), flush=True)
