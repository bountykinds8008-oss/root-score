# 12/16：1分前（と3分前・35秒前・10秒前）に見えたズレが、締切オッズでも残っているか。毎晩 live.py の最後に呼ばれ、rep-YYYYMMDD.json の 'drift' に書く
# 分かったこと（12/12・13・15、395点）：1分前に選んだ目は締切で86%がズレ+50%未満に戻り、オッズは中央値0.71倍に下がった（2連単全体は1.19倍に上がる）
# 使い方：python3 drift.py live/YYYYMMDD.json   ／  python3 drift.py all（ためた日を全部まとめて表示）
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import report
SNAPS = ['3', '1', 'h', 't', '0']
def syn(L): return 1 / sum(1 / v for v in L)
def gmap(O):
    ex, qu, tri = O.get('ex') or {}, O.get('qu') or {}, O.get('tri') or {}
    G = {}
    for k, o in ex.items():
        a, c = k.split('-'); L = [tri.get(f'{a}-{c}-{x}') for x in '123456' if x not in (a, c)]
        if o and all(L): G[('2連単', k)] = (o, o / syn(L))
    for k, o in qu.items():
        a, c = sorted(k.replace('-', '=').split('='))
        L = [ex.get(f'{a}-{c}'), ex.get(f'{c}-{a}')]
        if o and all(L): G[('2連複', f'{a}={c}')] = (o, o / syn(L))
    return G
def band_g(g): return '1.5-1.7' if g < 1.7 else '1.7-2' if g < 2 else '2-3'
def band_o(o): return '~10' if o <= 10 else '10-20' if o <= 20 else '20-50' if o <= 50 else '50-150'
def build(data, closing=None):
    """closing：{(jcd, r): odds} を渡すと @c の代わりに使う（12/14より前の日は raw の締切オッズ）"""
    races = data['races']; out = {}
    for snap in SNAPS:
        T = {}
        def add(k, kept, pay, ratio):
            x = T.setdefault(k, {'n': 0, 'kept': 0, 'cost': 0, 'back': 0, 'oratio': []})
            x['n'] += 1; x['kept'] += kept; x['cost'] += 100; x['back'] += pay; x['oratio'].append(round(ratio, 3))
        for key, s in races.items():
            if not key.endswith('@' + snap) or not s.get('res'): continue
            base = key.rsplit('@', 1)[0]
            if closing is not None:
                j, r = base.split('-'); O = closing.get((j, int(r)))
            else:
                c = races.get(base + '@c'); O = c and c.get('odds')
            if not O: continue
            CG = gmap(O)
            for row in report.build({'hd': data.get('hd'), 'races': {key: s}}, snap)['rows']:
                if row['kind'] not in ('2連単', '2連複'): continue
                k = row['k'] if row['t'] == '2連単' else '='.join(sorted(row['k'].split('=')))
                cg = CG.get((row['t'], k))
                if not cg: continue
                kept = cg[1] >= 1.5; pay = row['p'] * 100 // row['y']
                g1 = next((b['r'] for b in s['bets'] if b['t'] == row['t'] and (b['k'] == row['k'])), None) or 1.5
                for name in ('全部', '締切でも残った' if kept else '締切で消えた', row['t'], 'ズレ' + band_g(g1), '倍率' + band_o(row['o'])):
                    add(name, kept, pay, cg[0] / row['o'])
        for x in T.values():
            v = sorted(x.pop('oratio')); x['oratio_med'] = v[len(v) // 2] if v else None
        if T: out[snap] = T
    return out
def write(path, data):
    out = path.parent / f'rep-{path.stem}.json'
    rep = json.loads(out.read_text()) if out.exists() else {}
    rep['drift'] = build(data)
    out.write_text(json.dumps(rep, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    a = rep['drift'].get('1', {}).get('全部')
    if a: print('drift 1分前', a['n'], '点 締切でも残った', a['kept'], flush=True)
def summary():
    S = {}
    for f in sorted((ROOT / 'live').glob('rep-*.json')):
        for snap, T in (json.loads(f.read_text()).get('drift') or {}).items():
            for k, x in T.items():
                y = S.setdefault((snap, k), [0, 0, 0, 0]); y[0] += x['n']; y[1] += x['kept']; y[2] += x['cost']; y[3] += x['back']
    names = {'3': '3分前', '1': '1分前', 'h': '35秒前（アプリの確定）', 't': '20秒前', '0': '10秒前'}
    for (snap, k), (n, kept, c, b) in sorted(S.items(), key=lambda t: (SNAPS.index(t[0][0]), t[0][1])):
        print(f"{names[snap]} {k}: {n}点 締切でも残った{kept / n * 100:.0f}% 回収率{b / c * 100:.0f}%")
if __name__ == '__main__':
    if sys.argv[1] == 'all': summary()
    else:
        p = Path(sys.argv[1]); write(p, json.loads(p.read_text()))
