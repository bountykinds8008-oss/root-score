# Takuさんの感覚（12/16）：冬の寒い日はダッシュ勢（4〜6コース）が勝ちやすい。特に標高の高い場
# 気温は記録していないので月で見る（冬＝12〜2月、夏＝6〜8月）。1着率は公式成績（2021/11〜2026/7）、市場との比較は締切オッズ（2024/1/30〜2026/7/9）
# 使い方：python3 winter.py <ogr-history を展開したフォルダ>
import json, gzip, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
NAME = {'01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖', '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江',
        '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山', '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村'}
def season(m): return '冬' if m in (12, 1, 2) else '夏' if m in (6, 7, 8) else '春秋'
W = defaultdict(lambda: [0, 0])            # (場, 季節, 年度) -> レース, ダッシュ1着
M = defaultdict(lambda: [0, 0.0, 0])       # (場, 季節) -> レース, ダッシュ1着の見立て合計, 実際
OD = {}
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    m = int(d[4:6]); se = season(m); fy = int(d[:4]) - (1 if m <= 2 else 0)   # 冬は12〜2月を同じ年度に
    of = H / 'raw' / d[:4] / f'{d}.json.gz'
    O = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(of))['races']} if of.exists() else {}
    for r in rs:
        win = [b for b, x in r['boats'].items() if x['pos'] == '01']
        if len(win) != 1 or len(r['boats']) != 6: continue
        dash = {b for b, x in r['boats'].items() if x['course'] >= 4}
        hit = win[0] in dash
        for j in (r['j'], '全場'):
            a = W[(j, se, fy)]; a[0] += 1; a[1] += hit
        ex = (O.get((r['j'], r['r'])) or {}).get('ex') or {}
        if len([v for v in ex.values() if v]) >= 30:
            q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
            imp = sum(v for k, v in q.items() if k[0] in dash) / s
            for j in (r['j'], '全場'):
                b = M[(j, se)]; b[0] += 1; b[1] += imp; b[2] += hit
js = ['全場'] + sorted(NAME)
yrs = sorted({k[2] for k in W})
print('ダッシュ勢（4〜6コース）の1着率　冬／夏／春秋（年度ごとの冬）｜冬の実際÷見立て（2024〜2026）・夏・春秋')
for j in js:
    tot = {se: [sum(W[(j, se, y)][0] for y in yrs), sum(W[(j, se, y)][1] for y in yrs)] for se in ('冬', '夏', '春秋')}
    per = ' '.join(f"{y}:{W[(j, '冬', y)][1]/W[(j, '冬', y)][0]*100:.0f}" for y in yrs if W[(j, '冬', y)][0] >= 100)
    mk = ' '.join(f"{se}{M[(j, se)][2]/M[(j, se)][1]:.2f}（{M[(j, se)][0]}R）" for se in ('冬', '夏', '春秋') if M[(j, se)][1] > 0)
    print(f"{NAME.get(j, j)}: 冬{tot['冬'][1]/tot['冬'][0]*100:.1f}% 夏{tot['夏'][1]/tot['夏'][0]*100:.1f}% 春秋{tot['春秋'][1]/tot['春秋'][0]*100:.1f}%｜冬の年ごと {per}｜{mk}")
