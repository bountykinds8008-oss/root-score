# 1日のレポート：締切3分前（と1分前）のオッズで、オッズの差の勝ちパターンを全部買っていたら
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
    LV = {}
    for key, s in data['races'].items():
        if not key.endswith('@' + snap) or not s.get('res'): continue
        bets = s.get('bets', [])
        qz = {''.join(sorted(b['k'].replace('-', '=').split('='))) for b in bets if b['t'] == '2連複' and b['r'] >= 1.5}
        ez = {''.join(sorted(b['k'].split('-'))) for b in bets if b['t'] == '2連単' and 1.5 <= b['r'] < 3}
        pick = []
        for b in bets:
            t, k, o, g, pay = b['t'], b['k'], b['o'], b['r'], b.get('pay', 0)
            if s.get('jcd') == '24': continue   # 12/16夜 v10.12：大村は買わない
            if t == '2連単' and 1.5 <= g < 3 and o <= 300:   # 12/16夜：300倍まで
                a, c = k.split('-')
                if False: continue   # 12/16夜 v10.12：頭6・矛盾したズレも買う   # 矛盾したズレは買わない（12/13）。2着1号艇は12/16 v10.10 から外さない
                pick.append(b)
            elif t == '2連複' and g >= 1.5 and o <= 150 and '1' in k.replace('-', '=').split('='):   # 12/16夜：矛盾したズレも買う
                pick.append(b)
        pick = sorted(pick, key=lambda b: -b['r'])   # 12/16夜 v10.12：1レース最大5点をやめた
        if pick:
            bg = max(b['r'] for b in pick); low = any(b['t'] == '2連単' and b['o'] <= 50 for b in pick)
            L = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
        for b in pick:
            t, k, o, g, pay = b['t'], b['k'], b['o'], b['r'], b.get('pay', 0)
            if t == '2連単':
                a, c = k.split('-')
                st = 300 if g >= 2 else 200 if g >= 1.7 else 100
                st = min(300, st + 100) if o <= 50 else 100
                add('2連単', s, t, k, o, st, pay)
                exh = s.get('exh') or {}
                best = min(exh, key=exh.get) if len(exh) == 6 else None
                if ((s.get('wx') or {}).get('wind') or 0) >= 5:
                    add('風5m以上の上乗せ分', s, t, k, o, 100, pay)
                if a == '1' and st < 300 and (s.get('jcd') in ONE_STRONG or best == '1'):
                    add('1号艇の上乗せ分', s, t, k, o, 100, pay)
            else:
                st = 200 if g >= 2 else 100
                add('2連複', s, t, k.replace('-', '='), o, st, pay)
                if ((s.get('wx') or {}).get('wind') or 0) >= 5: add('風5m以上の上乗せ分', s, t, k.replace('-', '='), o, 100, pay)
            # レベル別（100円均一で比べる。表示用で合計には足さない）
            x = LV.setdefault(f'レベル{L}', {'n': 0, 'hit': 0, 'cost': 0, 'back': 0})
            x['n'] += 1; x['cost'] += 100; x['back'] += pay; x['hit'] += pay > 0
    return {'hd': data.get('hd'), 'snap': snap, 'types': T, 'levels': LV, 'rows': rows}

def write(path, data):
    rep = build(data)
    rep['one'] = build(data, '1')
    rep['half'] = build(data, 'h')   # 12/16 v10.11：アプリが確定する締切約32秒前に近い
    rep['twenty'] = build(data, 't')   # 約20秒前（手で押せる最後）   # 締切1分前に選んだ場合（ボートエッジの判定時刻）
    rep['close'] = build(data, 'c')   # 締切後の確定オッズで選んだ場合（12/14から）
    rep['close'].pop('rows', None)
    out = path.parent / f'rep-{path.stem}.json'
    out.write_text(json.dumps(rep, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('report', {k: v for k, v in rep['types'].items()}, flush=True)

if __name__ == '__main__':
    import sys
    p = Path(sys.argv[1]); write(p, json.loads(p.read_text()))
