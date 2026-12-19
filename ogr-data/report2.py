# 毎晩：アプリ（odds-app/web/odds.js v10.10）と同じ判定・同じ金額で、締切1分前（と3分前）に買っていたらの成績を出す。
# さらにルールごとに「そのルールが無かったら」の成績も出して、本番でどのルールが効いているかを毎日積み上げる（12/15）
# live.py の最後に呼ばれ、rep-YYYYMMDD.json の 'app' に書く。出走表（boats）・直前情報（bi）・レース名（title）が無い日は計算しない
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent
ONE_STRONG = {'04', '07', '08', '09', '17', '21', '23', '24'}
NIGHT = {'01', '07', '12', '15', '19', '20', '21', '24'}
V10 = 18   # 12/20 v10.28：レベル1のレースは買わない（5年分でS・Aのうち100%を割るのはレベル1だけ）。 12/18 v10.27：荒れる・堅いの分けをやめた（S・Aは全部）。 12/17 v10.22：SLITの荒れる・堅いで分ける（頭1の2連単は買わない、2連複は荒れるレースだけ）。 12/16夜 v10.20：S・Aの目だけ（Bは買わない）。 12/16夜 v10.17：人気先行の選手（選手ごとの人気と実力のずれ、racers/popbias.json）が入る目は外す。 12/16夜 v10.16（回収率で決め直し）：控える型・矛盾を戻す、150倍まで、条件+100は「ズレ+100%以上」「2着1号艇」だけ、券種混合・レベル4・5の+100・1号艇・風・展示1位・人気先行A級をやめた。 12/16夜 v10.13：条件の+100円（1〜4R・ズレ+100%以上・2連単50倍以下・2着1号艇）。 12/16夜 v10.11：頭6を買う・大村を買わない・2連単は300倍まで・最大5点／矛盾／遅い外枠／控える型／ナイター上乗せ／400円をやめた。 12/16 v10.10：2着1号艇を外す・頭1着型を外す をやめた（10未満にすると v10.9 の判定）
RULES = ['頭6・頭B2・2着1号艇を外す', '大整備で展示が悪い艇を外す', '1号艇の上乗せ', '風5m以上の上乗せ', '展示番長を外す', '頭が展示1位の上乗せ', 'ナイター7R以降の上乗せ',
         '控える型と踏み込む型を外す', 'モーター低調で展示上位', '頭1着型を外す', '矛盾したズレを外す', 'スタートの遅い外枠の頭を外す', 'ズレ+100%の400円', '人気先行A級の金額',
         '1レース最大5点', 'レベル4・5の+100円', 'レベル5を1,000円', '蒲郡特選の5号艇複勝', '券種混合の2連複', '計算で頭の見立てが下がる頭を外す', '条件の+100円', '人気先行の選手を外す', 'S・Aだけ', 'SLITの荒れる・堅い']
# 12/16追加：アプリの edgeRatios（racers/edge.json の係数・cut）と同じ計算。要素は appmodel.py の feats
_EDGE = None; _HD = ''
def edge_ratios(s):
    global _EDGE
    import math
    if _EDGE is None:
        try:
            import numpy as np
            src = (ROOT / 'appmodel.py').read_text(encoding='utf-8'); src = src[src.index('STRONG = ['):src.index('RACES = []')]
            ns = {'np': np, 'math': math, 're': re}; exec(src, ns)
            E = json.loads((ROOT / 'racers' / 'edge_age.json').read_text(encoding='utf-8'))   # 12/16 v10.9：年齢入り
            FJ = json.loads((ROOT / 'racers' / 'form.json').read_text()) or {}
            from agefeat import age_at, age_feats
            _EDGE = (ns['feats'], E, FJ.get('d') or {}, np, FJ.get('birth') or {}, age_at, age_feats)
        except Exception: _EDGE = False
    if not _EDGE: return None, 0
    feats, E, F, np, BIRTH, age_at, age_feats = _EDGE
    B = s.get('boats') or {}; bi = s.get('bi') or {}; EX = (s.get('odds') or {}).get('ex') or {}
    if not all(x in B for x in '123456') or len([v for v in EX.values() if v]) < 30: return None, E.get('cut', 0)
    q = {k: 1 / v for k, v in EX.items() if v}; t = sum(q.values())
    pm = np.array([sum(v for k, v in q.items() if k[0] == b) / t for b in '123456'])
    fo = lambda b: (F.get((B.get(b) or {}).get('t') or '') or [None])[0]
    X = feats(pm, B, fo, bi.get('ex') or {}, bi.get('tilt') or {}, bi.get('st') or {}, bi.get('parts') or {}, bi.get('wind'), s['jcd'], int(s['r']))
    if E.get('age'):
        hd = _HD
        A = [[float(v) for v in age_feats(b, (B.get(b) or {}).get('c'), age_at(BIRTH.get((B.get(b) or {}).get('t') or ''), hd))] for b in '123456']
        X = np.hstack([X, np.array(A)])
    sc = ((X - np.array(E['mu'])) / np.array(E['sd'])) @ np.array(E['w']); sc -= sc.max(); p = np.exp(sc); p /= p.sum()
    return {b: float(p[i] / pm[i]) for i, b in enumerate('123456')}, E.get('cut', 0)
_POP = None
def pop_of(t, d=None):   # 人気先行の選手なら 'p'（12/16夜 v10.17、ogr-data/popbias5.py）
    global _POP
    if _POP is None:
        try: _POP = json.loads((ROOT / 'racers' / 'popbias.json').read_text(encoding='utf-8')).get('d', {})
        except Exception: _POP = {}
    return _POP.get(t or '')
def load_racers():
    try: F = json.loads((ROOT / 'racers' / 'form.json').read_text())
    except Exception: F = {}
    try: T1 = json.loads((ROOT / 'racers' / 'type1.json').read_text()).get('d', {})
    except Exception: T1 = {}
    return set(F.get('ban', [])), set(F.get('fumi', [])), set(F.get('hikae', [])), F.get('st') or {}, T1
def weak_of(bi):
    ex = {b: v for b, v in (bi.get('ex') or {}).items() if v and 5 < v < 9}; parts = bi.get('parts') or {}
    v = sorted(ex.values()); w = {'out': [], 'best': None, 'rank': None, 'parts': parts, 'wind': bi.get('wind') or 0}
    if len(v) < 5: return w
    med = (v[2] + v[3]) / 2 if len(v) == 6 else v[len(v) // 2]
    w['out'] = [b for b in ex if ex[b] >= med + 0.04 and any(re.search('クランク|シリンダ|キャリボ|ピストン', p) for p in parts.get(b, []))]
    if len(v) == 6:
        w['best'] = min(ex, key=ex.get); w['rank'] = {b: i + 1 for i, b in enumerate(sorted(ex, key=ex.get))}
    return w
def capOf(o): return 500 if o <= 50 else 300
def tickets(s, R, off=frozenset()):
    BAN, FUMI, HIKAE, STP, T1 = R
    B = s.get('boats') or {}; w = weak_of(s.get('bi') or {}); jcd = s['jcd']; rno = s['r']
    if jcd == '24' and V10 >= 11: return [], 0   # 大村は買わない（5年分の5期間すべてで利益が増えた）
    bad = lambda x: x != '1' and x in B and str(B[x].get('c', '')).startswith('A') and 0 < (B[x].get('m2') or 0) < 30
    G = []
    for b in s.get('bets', []):
        if b['t'] not in ('2連単', '2連複'): continue
        g = dict(type=b['t'], combo=b['k'], odds=b['o'], ratio=b['r'], pay=b.get('pay', 0), out='', stake=100)
        if g['type'] == '2連単':
            a, c = g['combo'].split('-')
            if '頭6・頭B2・2着1号艇を外す' not in off and ((a == '6' and V10 < 11) or (B.get(a) or {}).get('c') == 'B2' or (c == '1' and V10 < 10)): g['out'] = 'x'
            if g['ratio'] >= 3: g['out'] = 'huge'
            elif g['odds'] <= 50:
                badA = [x for x in B if bad(x)]
                byA = (3 if g['ratio'] >= 2 else 2) if badA and not bad(a) and not bad(c) and '人気先行A級の金額' not in off and V10 < 13 else 1
                byG = 3 if g['ratio'] >= 2 else 2 if g['ratio'] >= 1.7 else 1
                g['stake'] = min(300, max(byA, byG) * 100 + 100)
                if g['ratio'] >= 2 and 'ズレ+100%の400円' not in off and V10 < 11: g['stake'] = 400
        G.append(g)
    isQuin = lambda g: g['type'] == '2連複' and not g['out'] and g['ratio'] >= 1.5 and g['odds'] <= 150 and '1' in g['combo'].replace('-', '=').split('=')
    for g in G:
        if g['type'] == '2連単' and not g['out'] and w['out'] and '大整備で展示が悪い艇を外す' not in off:
            if any(x in w['out'] for x in g['combo'].split('-')): g['out'] = 'w'
        if g['type'] == '2連単' and not g['out'] and g['combo'][0] == '1' and g['ratio'] >= 1.5 and (jcd in ONE_STRONG or w['best'] == '1') and '1号艇の上乗せ' not in off and V10 < 13:
            g['stake'] = min(capOf(g['odds']), g['stake'] + 100)
        if isQuin(g): g['stake'] = 300 if g['ratio'] >= 2 else 100
        ok = (g['type'] == '2連単' and not g['out'] and g['ratio'] >= 1.5) or isQuin(g)
        if ok and w['wind'] >= 5 and '風5m以上の上乗せ' not in off and V10 < 13: g['stake'] = min(capOf(g['odds']), g['stake'] + 100)
        if ok and g['type'] == '2連単' and w['rank']:
            a1 = g['combo'][0]; rk = w['rank'].get(a1); t1 = (B.get(a1) or {}).get('t')
            if rk and rk >= 5 and t1 in BAN and '展示番長を外す' not in off: g['out'] = 'ban'; g['stake'] = 100
            elif rk == 1 and '頭が展示1位の上乗せ' not in off and V10 < 13: g['stake'] = min(capOf(g['odds']), g['stake'] + 100)
        if ok and g['type'] == '2連単' and not g['out'] and jcd in NIGHT and rno >= 7 and 'ナイター7R以降の上乗せ' not in off and V10 < 11: g['stake'] = min(capOf(g['odds']), g['stake'] + 100)
        if ok and g['type'] == '2連単' and not g['out'] and g['combo'][0] in '456' and '控える型と踏み込む型を外す' not in off and (V10 < 11 or V10 >= 13):
            a1 = g['combo'][0]; t1 = (B.get(a1) or {}).get('t'); ti = (B.get(str(int(a1) - 1)) or {}).get('t')
            if t1 in HIKAE and ti in FUMI: g['out'] = 'hikae'
        if ok and g['type'] == '2連単' and not g['out'] and w['rank'] and 'モーター低調で展示上位' not in off:
            hit = lambda x: x in B and 0 < (B[x].get('m2') or 0) < 30 and w['rank'].get(x, 9) <= 2
            big = lambda x: hit(x) and any(re.search('クランク|シリンダ|キャリボ|ピストン|リング|ギヤ|キャブ', p) for p in w['parts'].get(x, []))
            ab = g['combo'].split('-')
            if any(big(x) for x in ab): g['out'] = 'motor'
            elif any(hit(x) for x in ab): g['stake'] = min(capOf(g['odds']), g['stake'] + 100)
    for g in G:
        if g['type'] == '2連単' and not g['out'] and '頭1着型を外す' not in off and V10 < 10:
            t = (B.get(g['combo'][0]) or {}).get('t')
            if t and g['combo'][0] in (T1.get(t) or ''): g['out'] = 'type1'
    if '矛盾したズレを外す' not in off and (V10 < 11 or V10 >= 13):
        key = lambda g: ''.join(sorted(re.split('[=-]', g['combo'])))
        qz = {key(g) for g in G if g['type'] == '2連複' and g['ratio'] >= 1.5}; ez = {key(g) for g in G if g['type'] == '2連単' and 1.5 <= g['ratio'] < 3}
        for g in G:
            if g['type'] == '2連単' and not g['out'] and g['ratio'] >= 1.5 and key(g) in qz: g['out'] = 'contra'
            if g['type'] == '2連複' and key(g) in ez: g['out'] = 'contra'
    if STP and len(B) == 6 and 'スタートの遅い外枠の頭を外す' not in off and V10 < 11:
        pr = {}
        for x in '123456':
            v = STP.get((B.get(x) or {}).get('t') or '')
            if v: pr[x] = (v[1] if int(x) <= 3 else v[2]) or v[0]
        if len(pr) == 6:
            avg = sum(pr.values()) / 6
            for g in G:
                if g['type'] == '2連単' and not g['out'] and g['ratio'] >= 1.5 and g['combo'][0] in '456' and pr[g['combo'][0]] - avg >= 0.02: g['out'] = 'slow'
    if '計算で頭の見立てが下がる頭を外す' not in off:
        er, cut = edge_ratios(s)
        if er and cut:
            for g in G:
                if g['type'] == '2連単' and not g['out'] and g['ratio'] >= 1.5 and er[g['combo'][0]] < cut: g['out'] = 'edge'
    O = s.get('odds') or {}; QU, EXA, TRI = O.get('qu') or {}, O.get('ex') or {}, O.get('tri') or {}
    if QU and '券種混合の2連複' not in off and V10 < 13:
        have = {g['combo'] for g in G if isQuin(g)}
        res2f = (s.get('res') or {}).get('2連複') or ['', 0]
        for k, qo in QU.items():
            if not qo or qo > 50: continue
            ck = k.replace('-', '=')
            if ck in have or any(g['type'] == '2連複' and g['combo'].replace('-', '=') == ck and g['out'] for g in G): continue
            x, y = ck.split('='); best = 0
            for p1, p2 in ((x, y), (y, x)):
                L = [TRI.get(f'{p1}-{p2}-{z}') for z in '123456' if z not in (x, y)] + [EXA.get(f'{p2}-{p1}')]
                if all(L): best = max(best, qo * sum(1 / v for v in L))
            if best >= 1.5: G.append(dict(type='2連複', combo=ck, odds=qo, ratio=1.49, pay=res2f[1] if res2f[0].replace('-', '=') == ck else 0, out='', stake=100, mix=1))
    if V10 >= 14 and '人気先行の選手を外す' not in off:
        for g in G:
            if g['out'] or g['type'] not in ('2連単', '2連複'): continue
            if any(pop_of((B.get(x) or {}).get('t'), s.get('_d')) == 'p' for x in re.split('[=-]', g['combo'])): g['out'] = 'pop'
    hot = [g for g in G if (g['type'] == '2連単' and g['ratio'] >= 1.5 and g['odds'] <= (300 if 11 <= V10 < 13 else 150) and not g['out']) or isQuin(g) or g.get('mix')]
    hot.sort(key=lambda g: -g['ratio'])
    if '1レース最大5点' not in off and V10 < 11: hot = hot[:5]
    out = [dict(g) for g in hot]
    lv = 0
    if out:
        lvg = [g for g in out if not g.get('mix')] or out
        bg = max(g['ratio'] for g in lvg); low = any(g['type'] == '2連単' and g['odds'] <= 50 for g in lvg)
        lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
        if lv >= 4 and 'レベル4・5の+100円' not in off and V10 < 13:
            for g in out:
                if not g.get('mix'): g['stake'] = min(300 if g['type'] == '2連複' else capOf(g['odds']), g['stake'] + 100)
        if lv == 5 and 'レベル5を1,000円' not in off:
            for g in out:
                if not g.get('mix'): g['stake'] = 1000
        if V10 >= 12 and '条件の+100円' not in off:   # 12/16夜 v10.13（タクゾーさん）：土台の目が条件に当てはまれば1つにつき+100円（5年分の5期間すべてでプラス）
            for g in out:
                up = (rno <= 4 and V10 < 13) + (not g.get('mix') and g['ratio'] >= 2) + (g['type'] == '2連単' and g['odds'] <= 50 and V10 < 13) + (g['type'] == '2連単' and g['combo'][2] == '1')
                g['stake'] += 100 * up
    if V10 >= 15 and 'S・Aだけ' not in off:   # 12/16夜 v10.20：S＝2連単でズレ+100%以上か計算が頭を1.05倍以上に上げた目、A＝2連単ズレ+70%以上・2連複ズレ+100%以上。それ以外（B）は買わない
        er, _c = edge_ratios(s)
        def tier(g):
            if g['type'] == '2連単' and (g['ratio'] >= 2 or (er or {}).get(g['combo'][0], 0) >= 1.05): return 'S'
            if (g['type'] == '2連単' and g['ratio'] >= 1.7) or (g['type'] == '2連複' and not g.get('mix') and g['ratio'] >= 2): return 'A'
            return 'B'
        out = [g for g in out if tier(g) != 'B']
        if V10 == 16 and 'SLITの荒れる・堅い' not in off:   # 12/17 v10.22：頭1号艇の2連単は買わない、2連複は荒れるレースだけ（slitproxy.py）
            import slitproxy
            are = slitproxy.verdict((s.get('odds') or {}).get('tri') or {}, 100, 30)
            out = [g for g in out if not (g['type'] == '2連単' and g['combo'][0] == '1') and not (g['type'] == '2連複' and are is False)]
        if V10 >= 18 and lv == 1: return [], lv   # 12/20 v10.28
        return out, lv
    if jcd == '07' and re.search('特選|特賞', s.get('title') or '') and '蒲郡特選の5号艇複勝' not in off:
        fk = dict(((s.get('pay') or {}).get('fuku') or []))
        out.append(dict(type='複勝', combo='5', odds=0, ratio=0, pay=fk.get('5', 0), stake=100))
    return out, lv
def evaluate(data, snap='1'):
    R = load_racers()
    races = [s for k, s in data['races'].items() if k.endswith('@' + snap) and s.get('res') and s.get('boats') and s.get('bi')]
    global _HD; _HD = data.get('hd') or ''
    global V10; V10 = 16 if _HD and _HD < '20261218' else 17 if _HD and _HD < '20261220' else 18   # 12/20から v10.28（レベル1は買わない）。 12/18：その日にアプリが使っていた決まりで数える（前の日の数字を後から変えない）
    def run(off=frozenset(), detail=False):
        c = b = n = h = 0; L = {}; T = {}; rows = []
        for s in races:
            ts, lv = tickets(s, R, off)
            for t in ts:
                p = t['pay'] * t['stake'] // 100
                c += t['stake']; b += p; n += 1; h += p > 0
                x = L.setdefault(str(lv), [0, 0, 0]); x[0] += 1; x[1] += t['stake']; x[2] += p
                if detail:   # 12/17 v10.24：アプリの結果画面に出す（券種別・レースごと）
                    y = T.setdefault(t['type'], {'n': 0, 'hit': 0, 'cost': 0, 'back': 0}); y['n'] += 1; y['hit'] += p > 0; y['cost'] += t['stake']; y['back'] += p
                    rows.append({'v': s.get('v', s.get('jcd')), 'r': s['r'], 't': t['type'], 'k': t['combo'], 'o': t['odds'], 'y': t['stake'], 'p': p, 'kind': t['type'], 'w': ((s.get('res') or {}).get(t['type']) or [''])[0], 'g': round(t.get('ratio') or 0, 2)})   # w＝その券種の当たり目、g＝ズレ（12/18）
        out = {'n': n, 'hit': h, 'cost': c, 'back': b, 'levels': L}
        if detail: out.update(types=T, rows=rows)
        return out
    base = run(detail=True)
    rules = {}
    for r in RULES:
        w = run(frozenset([r])); rules[r] = {'cost': w['cost'], 'back': w['back'], 'diff': (base['back'] - base['cost']) - (w['back'] - w['cost'])}
    # 候補（買い目には入れず、本番の記録で「もし買っていたら」を測る）
    cand = {}
    def add(name, n, c, b_):
        x = cand.setdefault(name, {'n': 0, 'cost': 0, 'back': 0}); x['n'] += n; x['cost'] += c; x['back'] += b_
    for s in races:
        for b in s.get('bets', []):
            if b['t'] == '3連複' and b['r'] >= 1.5 and b['o'] <= 50: add('3連複ズレ+50%以上・50倍まで（100円）', 1, 100, b.get('pay', 0))
    for s in races:   # 選手コメントは別に集計（若松・唐津の予想紙から。まだ記録には無い）
        pass
    return {'snap': snap, 'races': len(races), **base, 'rules': rules, 'cand': cand}
def write(path, data):
    out = path.parent / f'rep-{path.stem}.json'
    rep = json.loads(out.read_text()) if out.exists() else {}
    rep['app'] = {'one': evaluate(data, '1'), 'three': evaluate(data, '3'), 'ten': evaluate(data, '0'), 'half': evaluate(data, 'h'), 'twenty': evaluate(data, 't'), 'close': evaluate(data, 'c'), '_note': 'アプリ v10.22 と同じ判定・金額。rules の diff ＝そのルールがあったことで増えた利益（マイナスなら足を引っぱった）'}
    out.write_text(json.dumps(rep, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('report2', rep['app']['one']['races'], 'races', rep['app']['one']['cost'], rep['app']['one']['back'], flush=True)
if __name__ == '__main__':
    import sys
    p = Path(sys.argv[1]); write(p, json.loads(p.read_text()))
