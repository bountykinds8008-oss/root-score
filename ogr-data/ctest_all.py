# 選手コメントの強気・弱気 × 成績・締切オッズ（若松・唐津、年ごと。12/16）
# 使い方：python3 ctest.py <ogr-history を展開したフォルダ>
import gzip, glob, json, sys, re, pickle
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).parent))
import kfile
from cparse import parse_w
from cparse_k import parse_k
from tone import tone
H = Path(sys.argv[1]); OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else None
import importlib
VEN = {'wakamatsu': ('20', parse_w), 'karatsu': ('23', parse_k), 'tokoname': ('08', parse_w)}
for v, j in (('fukuoka', '22'), ('gamagori', '07'), ('hamanako', '06'), ('heiwajima', '04'), ('kojima', '16'), ('marugame', '15'), ('mikuni', '10'), ('miyajima', '17'), ('shimonoseki', '19')):
    VEN[v] = (j, importlib.import_module('cparse_' + v).parse)
rows = []; stat = defaultdict(lambda: [0, 0, 0])
def imp_of(d, j, rn):
    f = H / 'raw' / d[:4] / f'{d}.json.gz'
    if not f.exists(): return None
    if d not in imp_of.c: imp_of.c = {d: {(r['j'], int(r['r'])): r for r in json.load(gzip.open(f))['races']}}
    r = imp_of.c[d].get((j, rn))
    ex = (r or {}).get('ex') or {}
    if len([v for v in ex.values() if v]) < 30: return None
    q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
    return {b: sum(v for k, v in q.items() if k[0] == b) / s for b in '123456'}
imp_of.c = {}
for v, (jcd, parse) in VEN.items():
    for f in sorted(glob.glob(str(H / 'comments' / v / '*' / '*.gz'))):
        d = Path(f).name[:8]; kf = Path(__file__).parent / f'official/K/K{d[2:]}.txt'
        if not kf.exists(): continue
        K = [r for r in kfile.load(kf) if r['j'] == jcd]
        try: races = parse(gzip.open(f, 'rt').read(), d) if v == 'fukuoka' else parse(gzip.open(f, 'rt').read())
        except Exception: stat[v][2] += 1; continue
        for blk in races:
            ts = {b['t'] for b in blk}
            rr = [r for r in K if ts <= {x['toban'] for x in r['boats'].values()} or {x['toban'] for x in r['boats'].values()} <= ts and len(r['boats']) >= 5]
            if not rr: stat[v][1] += 1; continue
            r = rr[0]; stat[v][0] += 1
            lane = {x['toban']: b for b, x in r['boats'].items()}
            imp = imp_of(d, jcd, r['r'])
            for b in blk:
                if b['t'] not in lane: continue
                if '整備士見解' in (b.get('com') or ''): b['com'] = ''
                x = r['boats'][lane[b['t']]]
                rows.append(dict(v=v, d=d, r=r['r'], lane=lane[b['t']], t=b['t'], com=b['com'], tone=tone(b['com'])[0],
                                 pos=x['pos'], imp=imp[lane[b['t']]] if imp else None))
print({k: f'対応{a}R 対応できず{b}R 読めず{c}日' for k, (a, b, c) in stat.items()})
if OUT: pickle.dump(rows, open(OUT, 'wb'))
def cat(t): return '1:弱気(-1以下)' if t <= -1 else '2:どちらでもない(0)' if t == 0 else '3:やや強気(+1)' if t == 1 else '4:強気(+2以上)'
G = defaultdict(lambda: [0, 0, 0, 0.0, 0])   # 人数 1着 2着内 / オッズがある人数の 見立て合計 1着
for x in rows:
    if not x['com']: continue
    grp = '1号艇' if x['lane'] == '1' else '2〜6号艇'
    for per in (x['v'] + ' ' + x['d'][:4], x['v'] + ' 全期間', '全場 ' + x['d'][:4], '全場 全期間'):
        a = G[(per, grp, cat(x['tone']))]
        a[0] += 1; a[1] += x['pos'] == '01'; a[2] += x['pos'] in ('01', '02')
        if x['imp'] is not None: a[3] += x['imp']; a[4] += x['pos'] == '01'
for k in sorted(G):
    n, w, t2, s, w2 = G[k]
    print(' '.join(k), f'{n}人 1着{w/n*100:.1f}% 2着内{t2/n*100:.1f}%', f'| オッズ比 1着の実際÷見立て {w2/s:.2f}（見立て{s:.0f}人分）' if s > 20 else '')
