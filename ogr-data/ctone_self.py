# Takuさんの指摘（12/16）：言葉そのものではなく「その選手にしては」強気か弱気かで見る
# 選手ごとに、その日より前のコメントの平均の強さ（口ぐせ）を出し、今日のコメントとの差で分ける（未来の情報は使わない）
# 同じ日の同じ選手は1回だけ数える（2走の日は同じコメントが2回付くので、平均を作る時は日ごとに1回）
# 使い方：python3 ctone_self.py <crows_all.pkl> [場,場,...] [口ぐせを出す最少日数=8]
import pickle, sys
from collections import defaultdict
VS = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
MINH = int(sys.argv[3]) if len(sys.argv) > 3 else 8
R = [x for x in pickle.load(open(sys.argv[1], 'rb')) if x['com'] and (VS is None or x['v'] in VS)]
R.sort(key=lambda x: (x['d'], x['v'], x['r']))
hist = defaultdict(list); seen = {}; G = defaultdict(lambda: [0, 0, 0.0, 0])
day_buf = []; cur = None
def flush():
    for t, d, s in day_buf:
        if (t, d) not in seen: seen[(t, d)] = 1; hist[t].append(s)
    day_buf.clear()
for x in R:
    if x['d'] != cur: flush(); cur = x['d']
    h = hist[x['t']]
    day_buf.append((x['t'], x['d'], x['tone']))
    if len(h) < MINH: continue
    m = sum(h[-40:]) / len(h[-40:]); dv = x['tone'] - m
    k = '1:いつもよりかなり弱気(-1.5以下)' if dv <= -1.5 else '2:いつもより弱気(-1.5〜-0.5)' if dv <= -0.5 else '3:いつもどおり' if dv < 0.5 else '4:いつもより強気(+0.5〜1.5)' if dv < 1.5 else '5:いつもよりかなり強気(+1.5以上)'
    hb = '平均的に弱気な選手' if m <= -0.3 else '平均的に強気な選手' if m >= 0.8 else '中くらい'
    grp = '1号艇' if x['lane'] == '1' else '2〜6号艇'
    for key in ((grp, k, '全期間'), (grp, k, x['d'][:4]), (grp, '口ぐせ:' + hb + '・' + ('今日弱気' if x['tone'] <= -1 else '今日強気' if x['tone'] >= 2 else '今日ふつう'), '全期間')):
        a = G[key]; a[0] += 1; a[1] += x['pos'] == '01'
        if x['imp'] is not None: a[2] += x['imp']; a[3] += x['pos'] == '01'
for k in sorted(G):
    n, w, s, w2 = G[k]
    if k[2] in ('全期間', '2024', '2025', '2026') and n >= 100:
        print(' '.join(k), f'{n}人 1着{w/n*100:.1f}%', f'実際÷見立て {w2/s:.2f}（見立て{s:.0f}人分）' if s > 30 else '')
