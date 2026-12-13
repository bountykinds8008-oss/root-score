# 1日のレポート：締切3分前のオッズで、オッズの差の勝ちパターンを全部買っていたら
# live.py の最後に呼ばれ、ogr-data/live/rep-YYYYMMDD.json に書く（アプリの「結果」画面が読む）
import json
from pathlib import Path

ONE_STRONG = {'04', '07', '08', '09', '17', '21', '23', '24'}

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
                if a == '6' or c == '1' or g >= 3: continue
                st = 300 if g >= 2 else 200 if g >= 1.7 else 100
                st = min(300, st + 100) if o <= 50 else 100
                add('2連単', s, t, k, o, st, pay)
                # 1号艇の上乗せ（12/13から）：頭1号艇で「1号艇が売れ方より勝つ8場」か「1号艇が展示1位」なら+100円
                exh = s.get('exh') or {}
                best = min(exh, key=exh.get) if len(exh) == 6 else None
                if ((s.get('wx') or {}).get('wind') or 0) >= 5:
                    add('風5m以上の上乗せ分', s, t, k, o, 100, pay)
                if a == '1' and st < 300 and (s.get('jcd') in ONE_STRONG or best == '1'):
                    add('1号艇の上乗せ分', s, t, k, o, 100, pay)
            elif t == '2連複' and g >= 1.5 and o <= 150 and '1' in k.replace('-', '=').split('='):
                add('2連複', s, t, k.replace('-', '='), o, 200 if g >= 2 else 100, pay)
                if ((s.get('wx') or {}).get('wind') or 0) >= 5: add('風5m以上の上乗せ分', s, t, k.replace('-', '='), o, 100, pay)
    return {'hd': data.get('hd'), 'snap': snap, 'types': T, 'rows': rows}

def write(path, data):
    rep = build(data)
    out = path.parent / f'rep-{path.stem}.json'
    out.write_text(json.dumps(rep, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('report', {k: v for k, v in rep['types'].items()}, flush=True)

if __name__ == '__main__':
    import sys
    p = Path(sys.argv[1]); write(p, json.loads(p.read_text()))
