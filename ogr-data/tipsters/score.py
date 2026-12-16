# 予想家の成績をこちらで計算する（自己申告の的中・回収率は使わない）（12/17）
# 締切前に取れた予想だけ（parse.py）を、こちらの本番記録 live/YYYYMMDD.json の結果・締切オッズと突き合わせる
# 出すもの：tipsters/ranking.json（人ごとの成績）、tipsters/today.json（今日の予想と、エッジの買い目と重なった目）
#   回収率：1点100円で全部買ったとき
#   実際÷見込み：当たった数 ÷ 締切オッズから見た当たる見込み（0.75÷オッズの合計）。1より大きい＝オッズに入っていない分を当てている
import json, sys, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent; DATA = ROOT.parent
sys.path.insert(0, str(DATA)); sys.path.insert(0, str(ROOT))
import parse, report2
OK = {'2連単': 'ex', '2連複': 'qu', '3連単': 'tri'}
MIN_PTS = 300   # これ未満の人は「判定中」（ランキングに入れない）
def band(o):
    for x in (5, 10, 20, 50, 100):
        if o < x: return f'〜{x}倍'
    return '100倍〜'
_L = {}
def live(day):
    if day not in _L:
        f = DATA / 'live' / f'{day}.json'
        _L[day] = json.loads(f.read_text(encoding='utf-8')) if f.exists() else None
    return _L[day]
_E = {}
def edge(day, jcd, r):
    """その日のエッジの買い目（アプリと同じ判定・1分前と20秒前のどちらかで出た目）"""
    d = live(day)
    if not d: return set()
    k = (day, jcd, r)
    if k not in _E:
        R = report2.load_racers(); report2._HD = d.get('hd') or ''; out = set()
        for sn in ('1', 't'):
            s = d['races'].get(f'{jcd}-{r}@{sn}')
            if s and s.get('boats') and s.get('bi'):
                for t in report2.tickets(s, R)[0]: out.add((t['type'], t['combo']))
        _E[k] = out
    return _E[k]
def main():
    picks = parse.all_picks(); W = {}; today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y%m%d')
    todays = []
    for p in picks:
        d = live(p['day']); s = d and d['races'].get(f"{p['jcd']}-{p['r']}@c")
        ed = edge(p['day'], p['jcd'], p['r']) if d else set()
        if p.get('needdl'):   # 締切の書いていない当日の予想は、こちらが読んだ時刻が本当の締切の1分以上前のときだけ
            s1 = d and (d['races'].get(f"{p['jcd']}-{p['r']}@1") or s)
            if not s1 or dt.datetime.fromisoformat(p['seen']).timestamp() > s1['dl'] - 60: continue
        if p['day'] == today:
            todays.append({**p, 'edge': sorted(c for c in p['combos'] if (p['type'], c) in ed)})
        if not s or not s.get('res') or p['type'] not in s['res']: continue
        win, pay = s['res'][p['type']]; od = (s.get('odds') or {}).get(OK.get(p['type'], ''), {})
        w = W.setdefault(p['who'], {'days': set(), 'races': 0, 'pts': 0, 'back': 0, 'hits': 0, 'exp': 0.0, 'exp_pts': 0, 'exp_hits': 0,
                                    'band': {}, 'head1': [0, 0], 'edge': [0, 0, 0], 'type': {}})
        w['days'].add(p['day']); w['races'] += 1
        for c in p['combos']:
            hit = c == win; b = pay if hit else 0
            w['pts'] += 1; w['back'] += b; w['hits'] += hit
            ty = w['type'].setdefault(p['type'], [0, 0]); ty[0] += 1; ty[1] += b
            if p['type'] in ('2連単', '3連単'):
                w['head1'][0] += c[0] == '1'; w['head1'][1] += 1
            o = od.get(c)
            if o:
                w['exp'] += 0.75 / o; w['exp_pts'] += 1; w['exp_hits'] += hit
                x = w['band'].setdefault(band(o), [0, 0]); x[0] += 1; x[1] += b
            if (p['type'], c) in ed:
                w['edge'][0] += 1; w['edge'][1] += b; w['edge'][2] += hit
    rows = []
    for who, w in W.items():
        rows.append({'who': who, 'days': len(w['days']), 'races': w['races'], 'pts': w['pts'], 'cost': w['pts'] * 100, 'back': w['back'],
                     'roi': round(w['back'] / (w['pts'] * 100) * 100, 1) if w['pts'] else 0, 'hits': w['hits'],
                     'act_exp': round(w['exp_hits'] / w['exp'], 2) if w['exp'] else None,
                     'head1': round(w['head1'][0] / w['head1'][1] * 100) if w['head1'][1] else None,
                     'band': {k: {'pts': v[0], 'roi': round(v[1] / v[0], 1)} for k, v in sorted(w['band'].items())},
                     'type': {k: {'pts': v[0], 'roi': round(v[1] / v[0], 1)} for k, v in w['type'].items()},
                     'edge': {'pts': w['edge'][0], 'roi': round(w['edge'][1] / w['edge'][0], 1) if w['edge'][0] else None, 'hits': w['edge'][2]},
                     'judged': w['pts'] >= MIN_PTS})
    rows.sort(key=lambda x: (not x['judged'], -x['roi']))
    (ROOT / 'ranking.json').write_text(json.dumps({'made': dt.datetime.now().isoformat(timespec='seconds'), 'min_pts': MIN_PTS, 'rows': rows},
                                                  ensure_ascii=False, indent=1), encoding='utf-8')
    LINE = 107   # 12/17 タクゾーさん：載せるのは107%以上だけ（100%前後はブレで負ける）
    top = {r['who'] for r in rows if r['judged'] and r['roi'] >= LINE}
    for t in todays: t['top'] = t['who'] in top
    (ROOT / 'today.json').write_text(json.dumps({'day': today, 'picks': todays}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('人', len(rows), '今日の予想', len(todays), 'エッジと重なり', sum(1 for t in todays if t['edge']))
    for r in rows: print(r['who'], r['days'], '日', r['pts'], '点', r['roi'], '%', '実際÷見込み', r['act_exp'], 'エッジ重なり', r['edge'])
if __name__ == '__main__':
    main()
