# 予想家の過去の記事（archive/）を、手元の5年分の結果・締切オッズ・エッジの判定で採点する（12/17）
# 使い方：python score5.py <fast5のキャッシュのフォルダ> <popyear.json>
#   結果と払戻：公式の競走成績（official/K）。締切オッズとエッジの買い目（v10.22 と同じ判定）：fast5 のキャッシュ（2021/12/15〜2026/7/9）
#   投稿時刻がレースより前のものだけ（締切が書いてあればその前、なければ前の日か当日8時前。当日8時以降で締切が書いていないものは
#   番組表（official/B）の締切予定があればそれより前）
# 出力：tipsters/ranking5.json と、人ごとの買い目の行（scratch の picks5.pkl：要因の分析用）
import sys, json, pickle, re, datetime as dt
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent; OG = ROOT.parent
sys.path.insert(0, str(OG)); sys.path.insert(0, str(ROOT))
import parse, kpay, report2, fan
JST = dt.timezone(dt.timedelta(hours=9))
CACHE = Path(sys.argv[1]); POPY = sys.argv[2]
# --- 過去の記事から予想を読む（archive は got=pub。締切が書いてない当日8時以降は needdl）
# 12/17：書き換える人を外す。投稿時刻はレース前なのに、題名が「的中」「報告」「結果」になっている記事がある人は、
#   レース後に中身を書き換えている（note の投稿時刻は最初に出した時刻のまま）→ その人の過去の記事は全部使わない
def early(q):   # 締切前の投稿と言える予想か（締切の書いていない当日の予想は、どの場でもそれより早く締め切らない時刻と比べる）
    if not q['needdl']: return True
    d = q['day']; mi = 8 * 60 + 25 + (q['r'] - 1) * 23
    return dt.datetime.fromisoformat(q['seen']) < dt.datetime(int(d[:4]), int(d[4:6]), int(d[6:]), mi // 60, mi % 60, tzinfo=JST)
EDIT = re.compile(r'的中|報告|結果|払い?戻|回収|㊗|🎯|おめでと|ご馳走|ごちそう')
P = []; CHEAT = defaultdict(int)
for f in sorted((ROOT / 'archive').glob('*.jsonl')):
    for l in f.read_text(encoding='utf-8').splitlines():
        if not l.strip(): continue
        try:
            x = json.loads(l)
            if EDIT.search(x.get('title') or ''):
                if any(early(q) for q in parse.parse({**x, 'title': ''})): CHEAT[f"{x['src']}/{x['id']}"] += 1
                continue
            P.extend(parse.parse(x))
        except Exception as e: print('parse fail', f.name, e)
print('書き換えの跡がある人', len(CHEAT), dict(CHEAT), flush=True)
P = [p for p in P if p['who'] not in CHEAT]
M = {}
for p in P:
    k = (p['who'], p['day'], p['jcd'], p['r'], p['type'], p['needdl'])
    if k in M: M[k]['combos'] = sorted(set(M[k]['combos']) | set(p['combos']))
    else: M[k] = p
P = list(M.values()); print('予想（レース×券種）', len(P), '人', len({p['who'] for p in P}), flush=True)
# --- 締切予定（番組表）
DL = {}
def bdl(day):
    if day in DL: return DL[day]
    out = {}; f = OG / 'official/B' / f'B{day[2:]}.txt'
    if f.exists():
        jcd = None
        for line in f.read_text(encoding='utf-8').splitlines():
            m = re.match(r'^(\d\d)BBGN', line)
            if m: jcd = m.group(1); continue
            z = line.translate(str.maketrans('０１２３４５６７８９：Ｒ', '0123456789:R'))
            m = re.search(r'^\s*(\d{1,2})R.*電話投票締切予定(\d\d):(\d\d)', z)
            if m and jcd: out[(jcd, int(m.group(1)))] = (int(m.group(2)), int(m.group(3)))
    DL[day] = out; return out
# --- 結果（K）
KP = {}
def kres(day):
    if day not in KP:
        f = OG / 'official/K' / f'K{day[2:]}.txt'; KP[day] = kpay.load(f) if f.exists() else {}
    return KP[day]
# --- エッジの判定（v10.22）と締切オッズ：必要なレースだけ fast5 から
need = defaultdict(set)
for p in P: need[p['day']].add((p['jcd'], p['r']))
CUT = json.loads((OG / 'racers/edge_age.json').read_text()).get('cut', 0)
report2.edge_ratios = lambda s: (s.get('_er'), CUT)
SEX = {}
for f in sorted((OG / 'official/fan').glob('fan*.txt')):
    for r in fan.load(f): SEX[r['toban']] = '女' if r.get('sex') == 2 else '男'
Y = json.load(open(POPY)); RT = {}
for y, d in Y.items():
    rs = {t: (x[4] + 10) / (x[3] + 10) for t, x in d.items() if x[0] >= 60}
    for sx in ('男', '女'):
        v = sorted(r for t, r in rs.items() if SEX.get(t) == sx)
        if v:
            lo = v[len(v) // 5]
            for t, r in rs.items():
                if SEX.get(t) == sx and r <= lo: RT[(y, t)] = 'p'
report2.pop_of = lambda t, d=None: RT.get((str(int(d[:4]) - 1), t)) if d else None
R0 = report2.load_racers(); RACE = {}
for f in sorted(CACHE.glob('fast5_*.pkl')):
    d = pickle.load(open(f, 'rb'))
    for s in d['RACES']:
        k = (s['jcd'], int(s['r']))
        if k not in need.get(s['_d'], ()): continue
        ed = {(t['type'], t['combo']): t['stake'] for t in report2.tickets(s, d['RM'].get(s['_d'][:6], R0), frozenset())[0] if t['type'] != '複勝'}
        od = s.get('odds') or {}
        RACE[(s['_d'],) + k] = {'ex': od.get('ex') or {}, 'qu': od.get('qu') or {}, 'tri': od.get('tri') or {}, 'edge': ed,
                                'g': {b['k']: b['r'] for b in s.get('bets', []) if b['t'] in ('2連単', '2連複')}}
    del d; print('fast5', f.name, len(RACE), flush=True)
OK = {'2連単': 'ex', '2連複': 'qu', '3連単': 'tri'}
rows = []   # 1目ずつ：人, 日, 場, R, 券種, 目, 当たり, 払戻, 締切オッズ, エッジ, ズレ
drop = defaultdict(int)
for p in P:
    day = p['day']; jcd = p['jcd']; r = p['r']
    if p['needdl']:
        dl = bdl(day).get((jcd, r))
        if not dl:   # 番組表が取れない（公式のダウンロードは今アクセス拒否）→ どの場でもそれより早くは締め切らない時刻（モーニングの1Rが8:25ごろ、1Rごとに23分以上）
            mi = 8 * 60 + 25 + (r - 1) * 23; dl = (mi // 60, mi % 60)
        if dt.datetime.fromisoformat(p['seen']) >= dt.datetime(int(day[:4]), int(day[4:6]), int(day[6:]), *dl, tzinfo=JST) - dt.timedelta(minutes=1):
            drop['締切後'] += 1; continue
    res = kres(day).get((jcd, r))
    if not res or p['type'] not in res: drop['結果なし'] += 1; continue
    win, pay = res[p['type']]; R = RACE.get((day, jcd, r))
    for c in p['combos']:
        o = R and R[OK[p['type']]].get(c) if p['type'] in OK else None
        rows.append((p['who'], day, jcd, r, p['type'], c, c == win, pay if c == win else 0, o,
                     (R['edge'].get((p['type'], c)) if R else None), (R['g'].get(c) if R else None), R is not None))
print('目', len(rows), '除いた', dict(drop), flush=True)
pickle.dump(rows, open(CACHE / 'picks5.pkl', 'wb'))
pickle.dump({k: v['edge'] for k, v in RACE.items()}, open(CACHE / 'edge5.pkl', 'wb'))   # レースごとのエッジの買い目（v10.22、金額つき）
W = defaultdict(lambda: {'d': set(), 'pts': 0, 'back': 0, 'hits': 0, 'exp': 0.0, 'eh': 0, 'edge': [0, 0, 0], 'y': defaultdict(lambda: [0, 0])})
NOW = dt.datetime.now(JST).date()
def per(w, n):   # 直近 n 日の成績（12/17：ランキングは直近1〜2年で決める）
    L = [x for x in w['rows'] if (NOW - dt.date(int(x[0][:4]), int(x[0][4:6]), int(x[0][6:]))).days <= n]
    return {'pts': len(L), 'roi': round(sum(x[1] for x in L) / len(L), 1) if L else None}
for who, day, jcd, r, typ, c, hit, b, o, ed, g, inR in rows:
    w = W[who]; w.setdefault('rows', []).append((day, b)); w['d'].add(day); w['pts'] += 1; w['back'] += b; w['hits'] += hit
    y = w['y'][day[:4]]; y[0] += 1; y[1] += b
    if o: w['exp'] += 0.75 / o; w['eh'] += hit
    if ed: w['edge'][0] += 1; w['edge'][1] += b; w['edge'][2] += hit
out = []
for who, w in W.items():
    out.append({'who': who, 'cheat': CHEAT.get(who, 0), 'days': len(w['d']), 'first': min(w['d']), 'last': max(w['d']), 'pts': w['pts'], 'roi': round(w['back'] / w['pts'], 1),
                'hits': w['hits'], 'act_exp': round(w['eh'] / w['exp'], 3) if w['exp'] else None,
                'years': {k: {'pts': v[0], 'roi': round(v[1] / v[0], 1)} for k, v in sorted(w['y'].items())},
                'y1': per(w, 365), 'y2': per(w, 730),
                'edge': {'pts': w['edge'][0], 'roi': round(w['edge'][1] / w['edge'][0], 1) if w['edge'][0] else None, 'hits': w['edge'][2]}})
out.sort(key=lambda x: (x['y2']['pts'] < 300, -(x['y2']['roi'] or 0)))   # 直近2年で300点以上の人を、直近2年の回収率の順に
out = [x for x in out if x['y2']['pts'] >= 300 and (x['y2']['roi'] or 0) >= 107]   # 12/17 タクゾーさん：直近2年300点以上で107%以上の人だけ載せる
(ROOT / 'ranking5.json').write_text(json.dumps({'made': dt.datetime.now(JST).isoformat(timespec='seconds'), 'rows': out}, ensure_ascii=False, indent=1), encoding='utf-8')
for x in out: print(x['who'], '2年', x['y2'], '1年', x['y1'], '全', x['pts'], '点', x['roi'], '%', '実際÷見込み', x['act_exp'], 'エッジ重なり', x['edge'], x['first'], '〜', x['last'])
