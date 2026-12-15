# Takuさんの案（12/16）：2号艇と3号艇が同じくらいの時、2の差しと3の握り（まくり）のどちらが有利かは場による
# 「同じくらい」＝締切オッズ（2連単）から見た1着の見立てが、2と3で1.25倍以内。1〜3コースが枠どおりのレースだけ
# 3期間（2024/1/30〜12、2025、2026/1〜7/9）で、場ごとに 2・3号艇の1着の実際÷見立て と 決まり手
# 使い方：python3 sashi23.py <ogr-history を展開したフォルダ>
import json, gzip, sys, re, statistics as stt
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
NAME = {'01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖', '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江',
        '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山', '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村'}
def kim(path):
    out = {}; j = rn = None
    for l in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', l)
        if m: rn = int(m.group(1)); continue
        if '着 艇 登番' in l and j and rn: out[(j, rn)] = l.split('ﾚｰｽﾀｲﾑ')[-1].strip()
    return out
G = defaultdict(lambda: [0, 0.0, 0, 0.0, 0, 0, 0, 0.0, 0])   # レース, 2見立て, 2の1着, 3見立て, 3の1着, 2の差し勝ち, 3のまくり系勝ち, 1見立て, 1の1着
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if not '20240130' <= d <= '20260709': continue
    of = H / 'raw' / d[:4] / f'{d}.json.gz'
    if not of.exists(): continue
    O = {(r['j'], int(r['r'])): r for r in json.load(gzip.open(of))['races']}
    try: rs = kfile.load(f); km = kim(f)
    except Exception: continue
    per = d[:4]
    for r in rs:
        B = r['boats']
        if len(B) != 6 or any(B[b]['course'] != int(b) for b in '123'): continue
        ex = (O.get((r['j'], r['r'])) or {}).get('ex') or {}
        if len([v for v in ex.values() if v]) < 30: continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        w = {b: sum(v for k, v in q.items() if k[0] == b) / s for b in '123'}
        if not 0.8 <= w['2'] / w['3'] <= 1.25: continue
        win = [b for b, x in B.items() if x['pos'] == '01']
        if len(win) != 1: continue
        k = km.get((r['j'], r['r']), '')
        for key in ((r['j'], per), (r['j'], '計'), ('全', per), ('全', '計')):
            a = G[key]; a[0] += 1; a[1] += w['2']; a[2] += win[0] == '2'; a[3] += w['3']; a[4] += win[0] == '3'
            a[5] += win[0] == '2' and k.startswith('差し'); a[6] += win[0] == '3' and k.startswith('まくり'); a[7] += w['1']; a[8] += win[0] == '1'
pers = ['2024', '2025', '2026']
print('2と3が同じくらいのレース：2号艇・3号艇の1着の実際÷見立て（2024／2025／2026｜計）、計の決まり手')
D = {}
for j in ['全'] + sorted(NAME):
    a = G[(j, '計')]
    if not a[0]: continue
    r2 = [G[(j, p)][2] / G[(j, p)][1] if G[(j, p)][1] else 0 for p in pers]; r3 = [G[(j, p)][4] / G[(j, p)][3] if G[(j, p)][3] else 0 for p in pers]
    D[j] = [x - y for x, y in zip(r2, r3)]
    print(f"{NAME.get(j, '全場')}: {a[0]}R  2号艇 {'／'.join(f'{x:.2f}' for x in r2)}｜{a[2]/a[1]:.2f}  3号艇 {'／'.join(f'{x:.2f}' for x in r3)}｜{a[4]/a[3]:.2f}  "
          f"1号艇{a[8]/a[7]:.2f}  2の差し{a[5]}・3のまくり系{a[6]}  差（2−3）{'／'.join(f'{x:+.2f}' for x in D[j])}")
js = [j for j in D if j != '全']
for p, q in ((0, 1), (1, 2), (0, 2)):
    print(f'場ごとの「2−3」の相関 {pers[p]}↔{pers[q]}:', round(stt.correlation([D[j][p] for j in js], [D[j][q] for j in js]), 2))
