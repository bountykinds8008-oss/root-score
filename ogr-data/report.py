# 1日のレポート：締切3分前のオッズで、オッズの差の勝ちパターンを全部買っていたら
# live.py の最後に呼ばれ、ogr-data/live/rep-YYYYMMDD.json に書く（アプリの「結果」画面が読む）
import json
from pathlib import Path

def syn(os_):
    return 1 / sum(1 / o for o in os_) if os_ and all(os_) else 0

def build(data, snap='3'):
    T = {}
    rows = []
    def add(kind, s, t, combo, odds, stake, pay):
        x = T.setdefault(kind, {'n': 0, 'hit': 0, 'cost': 0, 'back': 0})
        x['n'] += 1; x['cost'] += stake; x['back'] += pay * stake // 100; x['hit'] += pay > 0
        rows.append({'v': s.get('v', s.get('jcd')), 'r': s['r'], 't': t, 'k': combo, 'o': odds, 'y': stake, 'p': pay * stake // 100, 'kind': kind})
    for key, s in data['races'].items():
        if not key.endswith('@' + snap) or not s.get('res'): continue
        for b in s.get('bets', []):
            t, k, o, g, pay = b['t'], b['k'], b['o'], b['r'], b.get('pay', 0)
            if t == '2連単' and g >= 1.5 and o <= 150:
                a, c = k.split('-')
                if a == '6' or c == '1': continue
                if g >= 3: add('大口ズレ（試験中）', s, t, k, o, 100, pay); continue
                st = 300 if g >= 2 else 200 if g >= 1.7 else 100
                st = min(300, st + 100) if o <= 50 else 100
                add('2連単', s, t, k, o, st, pay)
            elif t == '2連複' and g >= 1.5 and o <= 150 and '1' in k.replace('-', '=').split('='):
                add('2連複', s, t, k.replace('-', '='), o, 100, pay)
        od, pp = s.get('odds') or {}, s.get('pay') or {}
        ex = od.get('ex') or {}
        pt, pf = dict(map(tuple, pp.get('tan', []))), dict(map(tuple, pp.get('fuku', [])))
        B = '123456'
        for a, o in (od.get('tan') or {}).items():
            sy = syn([ex.get(f'{a}-{x}') for x in B if x != a])
            if sy and o / sy >= 1.5 and o <= 50: add('単勝（試験中）', s, '単勝', a, o, 100, pt.get(a, 0))
        for a, rg in (od.get('fuku') or {}).items():
            sy = syn([ex.get(f'{a}-{x}') for x in B if x != a] + [ex.get(f'{x}-{a}') for x in B if x != a])
            if sy and rg[0] / sy >= 1.5: add('複勝（試験中）', s, '複勝', a, rg[0], 100, pf.get(a, 0))
    return {'hd': data.get('hd'), 'snap': snap, 'types': T, 'rows': rows}

def write(path, data):
    rep = build(data)
    out = path.parent / f'rep-{path.stem}.json'
    out.write_text(json.dumps(rep, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('report', {k: v for k, v in rep['types'].items()}, flush=True)

if __name__ == '__main__':
    import sys
    p = Path(sys.argv[1]); write(p, json.loads(p.read_text()))
