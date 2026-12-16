# 回収率で決める（12/16夜、タクゾーさん「あくまでも回収率。1円でも増える方がいい」）
# 5年分（締切オッズ）を読み込み済みのファイル（FAST5 フォルダの fast5_*.pkl）で、今のアプリ（report2.py）のルールを1つずつ戻した／外した時の回収率を比べる
# 使い方：FAST5=<フォルダ> python3 roi.py   （flags を old*＝前の決まりに戻す、no*＝条件の+100円を外す）
import os, sys, json, pickle, re
from pathlib import Path
from collections import defaultdict
OG = Path(__file__).resolve().parent; sys.path.insert(0, str(OG))
import report2
src = (OG / 'report2.py').read_text(encoding='utf-8')
P = [("if jcd == '24' and V10 >= 11:", "if jcd == '24' and 'old大村' not in off:"),
     ("(a == '6' and V10 < 11)", "(a == '6' and 'old頭6' in off)"), ("(c == '1' and V10 < 10)", "(c == '1' and 'old2着1' in off)"),
     ("and 'ズレ+100%の400円' not in off and V10 < 11:", "and 'old400' in off:"),
     ("and 'ナイター7R以降の上乗せ' not in off and V10 < 11:", "and 'oldナイター' in off:"),
     ("and '控える型と踏み込む型を外す' not in off and V10 < 11:", "and 'old控える' in off:"),
     ("and '頭1着型を外す' not in off and V10 < 10:", "and 'old1着型' in off:"),
     ("if '矛盾したズレを外す' not in off and V10 < 11:", "if 'old矛盾' in off:"),
     ("and 'スタートの遅い外枠の頭を外す' not in off and V10 < 11:", "and 'old遅い' in off:"),
     ("(300 if V10 >= 11 else 150)", "(150 if 'old150' in off else 300)"),
     ("if '1レース最大5点' not in off and V10 < 11:", "if 'old最大5' in off:"),
     ("up = (rno <= 4) + (not g.get('mix') and g['ratio'] >= 2) + (g['type'] == '2連単' and g['odds'] <= 50) + (g['type'] == '2連単' and g['combo'][2] == '1')",
      "up = (rno <= 4 and 'no1-4R' not in off) + (not g.get('mix') and g['ratio'] >= 2 and 'noズレ2' not in off) + (g['type'] == '2連単' and g['odds'] <= 50 and 'no50倍' not in off) + (g['type'] == '2連単' and g['combo'][2] == '1' and 'no2着1' not in off)")]
for a, b in P:
    assert src.count(a) == 1, a; src = src.replace(a, b)
exec(compile(src, 'report2x', 'exec'), report2.__dict__)
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
R0 = report2.load_racers()
F = Path(os.environ.get('FAST5', '/tmp'))
PER = []
for f in sorted(F.glob('fast5_*.pkl')):
    d = pickle.load(open(f, 'rb')); PER.append((f.stem[6:], d['RACES'], d['RM']))
def run(off):
    out = {}
    for name, RACES, RM in PER:
        c = b = 0
        for s in RACES:
            ts, lv = report2.tickets(s, RM.get(s['_d'][:6], R0), off)
            for t in ts:
                if t['type'] == '複勝': continue
                c += t['stake']; b += t['pay'] * t['stake'] // 100
        out[name] = (c, b)
    return out
def roi(o): c = sum(v[0] for v in o.values()); b = sum(v[1] for v in o.values()); return b / c * 100, c, b
FL = sys.argv[1:] or ['old頭6', 'old2着1', 'old1着型', 'old400', 'oldナイター', 'old控える', 'old矛盾', 'old遅い', 'old150', 'old最大5', 'old大村',
                     'no1-4R', 'noズレ2', 'no50倍', 'no2着1', '計算で頭の見立てが下がる頭を外す', '券種混合の2連複', 'レベル5を1,000円', 'レベル4・5の+100円',
                     '1号艇の上乗せ', '風5m以上の上乗せ', '頭が展示1位の上乗せ', 'モーター低調で展示上位', '展示番長を外す', '大整備で展示が悪い艇を外す', '人気先行A級の金額']
B = run(frozenset()); r0, c0, b0 = roi(B)
print(f'今のアプリ: 回収率{r0:.2f}% 買い{c0:,} 利益{b0-c0:+,}  期間ごと ' + ' '.join(f"{k[:6]}:{v[1]/v[0]*100:.1f}" for k, v in B.items()), flush=True)
for fl in FL:
    W = run(frozenset([fl])); r, c, b = roi(W)
    up = sum(1 for k in B if W[k][1] / W[k][0] > B[k][1] / B[k][0])
    print(f'  {fl}: 回収率{r:.2f}%（{r-r0:+.2f}） 期間ごとに上がった{up}/{len(B)}  買い{c-c0:+,}', flush=True)
