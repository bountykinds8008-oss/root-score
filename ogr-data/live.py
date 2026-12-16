# オッズの差：締切の約1分前のオッズを実際に記録して、あとで結果と答え合わせする
# 使い方：END=13:15 python ogr-data/live.py（その時刻まで見張る。最後の区間は END=23:00）
import json, os, re, sys, time, datetime as dt, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim
import ext   # 単勝・複勝・拡連複の読み取り

JST = dt.timezone(dt.timedelta(hours=9))
ROOT = Path(__file__).resolve().parent
# 締切の約3分前と約1分前の2回、オッズを取る（3分前に買っても通用するかを比べるため）
SNAPS = [('3', 200, 140), ('1', 80, 20), ('h', 45, 28), ('t', 25, 17), ('0', 16, 4), ('c', -100, -400)]   # 12/16 v10.11：アプリは締切約32秒前に取り直して確定（h がいちばん近い）。t＝約20秒前（Takuさんが手で押せる最後）   # h＝締切約35秒前（12/16追加：手で買うには20秒前には目が出ていないと間に合わない。35秒前のオッズで決めたらどうなるか）   # 0＝締切約10秒前（12/15追加：買える一番最後のオッズで成績がどうなるかを測る）   # (名前, 何秒前から, 何秒前まで)。c＝締切後の確定オッズ（12/14）

def now(): return dt.datetime.now(JST)

def schedule(hd):
    idx = sim.get(f'{sim.BASE}/index?hd={hd}')
    jcds = sorted(set(re.findall(r'raceindex\?jcd=(\d{2})&amp;hd=\d{8}', idx)))
    races = []
    for j in jcds:
        try:
            h = sim.get(f'{sim.BASE}/raceindex?jcd={j}&hd={hd}')
            for m in re.finditer(r'racelist\?rno=(\d+)&amp;jcd=\d+&amp;hd=\d+">\d+R</a>\s*</td>\s*<td[^>]*>([\d:]+)</td>', h):
                hh, mm = map(int, m.group(2).split(':'))
                d = now().replace(hour=hh, minute=mm, second=0, microsecond=0)
                races.append({'jcd': j, 'v': sim.VEN.get(j, j), 'r': int(m.group(1)), 'dl': d.timestamp()})
        except Exception as e:
            print('raceindex fail', j, e, flush=True)
    return sorted(races, key=lambda x: x['dl'])

RL = {}   # 出走表はレースごとに1回だけ取る（12/15：アプリと同じ判定を毎晩計算するため）
def racelist(hd, rc):
    k = (rc['jcd'], rc['r'])
    if k not in RL:
        try:
            h = sim.get(f"{sim.BASE}/racelist?rno={rc['r']}&jcd={rc['jcd']}&hd={hd}")
            b = sim.racelist(h) or {}
            tb = {}
            i = h.find('is-tableFixed__3rdadd'); blk = h[i:h.find('</table>', i)] if i >= 0 else ''
            for tbd in re.findall(r'<tbody[^>]*>([\s\S]*?)</tbody>', blk):
                c = re.findall(r'<td[^>]*>([\s\S]*?)</td>', (re.findall(r'<tr[^>]*>([\s\S]*?)</tr>', tbd) or [''])[0])
                if len(c) >= 7:
                    n = sim.lines(c[0]); m = re.search(r'toban=(\d+)', c[2])
                    if n and m: tb[n[0].translate(str.maketrans('１２３４５６', '123456'))] = m.group(1)
            for x, t in tb.items():
                if x in b: b[x]['t'] = t
            tm = re.search(r'title16_titleDetail__add2020">\s*([^<\n]+)', h)
            RL[k] = {'boats': b, 'title': tm.group(1).strip() if tm else ''}
        except Exception:
            return {'boats': {}, 'title': ''}
    return RL[k]

def snap(hd, rc):
    q = f"rno={rc['r']}&jcd={rc['jcd']}&hd={hd}"
    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        h2, h3t, h3f, htf, hk, hb = ex.map(lambda p: sim.get(f'{sim.BASE}/{p}?{q}'), ['odds2tf', 'odds3t', 'odds3f', 'oddstf', 'oddsk', 'beforeinfo'])
    if '該当レースは中止' in h2: return None
    exa, qu = sim.parse2(h2); tri = sim.parse3(h3t, True); trio = sim.parse3(h3f, False)
    if not exa or not tri: return None
    bets = [{'t': t, 'k': k, 'o': o, 'r': round(r, 3)} for t, k, o, r in sim.gaps(exa, qu, tri, trio) if r >= 1.15]
    m = re.search(r'tab4_refreshText[^>]*>([\s\S]*?)</p>', h3t)
    return {'v': rc['v'], 'r': rc['r'], 'jcd': rc['jcd'], 'dl': rc['dl'], 'at': round(t0), 'before': round(rc['dl'] - time.time()),
            'upd': re.sub(r'<[^>]+>|\s', '', m.group(1)) if m else '', 'bets': bets,
            # 3分前・1分前のオッズを全部残す（単勝・複勝・拡連複のズレを、買う時点のオッズで確かめるため）
            'wx': weather(hb),
            # 展示タイム（1号艇が展示1位なら2連単+100円のルールを、毎日の成績で確かめるため）
            'exh': before_ex(hb),
            # 12/15：アプリと同じ判定を毎晩するため、直前情報（チルト・部品・スタート展示）と出走表（級・勝率・モーター・登録番号）・レース名も残す
            'bi': before_all(hb), **racelist(hd, rc),
            'odds': {'ex': exa, 'qu': qu, 'tri': tri, 'tan': ext.parse_tf(htf)[0], 'fuku': ext.parse_tf(htf)[1], 'wide': ext.parse_wide(hk)}}

def before_all(h):
    try:
        import before
        return before.parse(h)
    except Exception:
        return {}

def before_ex(h):
    try:
        import before
        return before.parse(h)['ex']
    except Exception:
        return {}

def weather(h):
    # 直前情報の風・波・天気（風向きの番号は公式サイトの is-windN。季節や風で成績が変わるかを後で確かめるため）
    def f(pat):
        m = re.search(pat, h)
        return m.group(1) if m else None
    num_ = lambda v: float(re.sub(r'[^\d.]', '', v)) if v and re.sub(r'[^\d.]', '', v) else None
    return {'wind': num_(f(r'is-wind">[\s\S]*?LabelData">([^<]*)<')),
            'dir': int(f(r'is-windDirection">\s*<p class="weather1_bodyUnitImage\s*is-wind(\d+)"') or 0) or None,
            'wave': num_(f(r'is-wave">[\s\S]*?LabelData">([^<]*)<')),
            'sky': f(r'is-weather">[\s\S]*?LabelTitle">([^<]*)<'),
            # 12/16追加：気温・水温
            'temp': num_(f(r'is-direction">[\s\S]*?LabelData">([^<]*)<')),
            'wtemp': num_(f(r'is-waterTemperature">[\s\S]*?LabelData">([^<]*)<'))}

def main():
    hd = now().strftime('%Y%m%d')
    path = ROOT / 'live' / f'{hd}.json'
    data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'hd': hd, 'races': {}}
    hh, mm = map(int, os.environ.get('END', '23:00').split(':'))
    end = now().replace(hour=hh, minute=mm, second=0, microsecond=0).timestamp()
    races = schedule(hd)
    print(hd, 'races', len(races), 'until', os.environ.get('END'), flush=True)
    lock = threading.Lock()
    pool = ThreadPoolExecutor(4)
    def job(rc, key):
        try:
            s = snap(hd, rc)
            if s:
                with lock: data['races'][key] = s
                print(now().strftime('%H:%M:%S'), key, s['v'], s['r'], 'R', f"{s['before']}s前", 'bets', len(s['bets']), flush=True)
        except Exception as e:
            print('snap fail', key, e, flush=True)
    started = set(data['races'])
    stop = threading.Event()
    def publisher():   # 12/16夜：30分ごとに結果を取ってアプリの「今日」の数字を更新
        while not stop.wait(1800):
            try: finish(data, path, hd, lock, publish=True)
            except Exception as e: print('publisher fail', e, flush=True)
    threading.Thread(target=publisher, daemon=True).start()
    keys = lambda rc: [f"{rc['jcd']}-{rc['r']}@{n}" for n, _, _ in SNAPS]
    last_save = time.time()
    while time.time() < end:
        t = time.time()
        if t - last_save >= 600:   # 12/16：10分ごとに途中まで保存（時間切れで止められても、その区間の記録が消えないように）
            with lock: txt = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
            path.parent.mkdir(exist_ok=True); path.write_text(txt, encoding='utf-8'); last_save = t
        for rc in races:
            for n, a, b in SNAPS:
                key = f"{rc['jcd']}-{rc['r']}@{n}"
                if key in started: continue
                if rc['dl'] - a <= t < rc['dl'] - b:
                    started.add(key); pool.submit(job, rc, key)
                elif t >= rc['dl'] - b:
                    started.add(key)   # 間に合わなかった（区間の切れ目など）
        if all(k in started for rc in races for k in keys(rc)): break
        time.sleep(3)
    pool.shutdown(wait=True)
    # 最後のレースまで見張り終えたら、結果が出るまで待つ（区間の終わりまで）
    if races and all(k in started for rc in races for k in keys(rc)):
        wait_to = min(end, max(rc['dl'] for rc in races) + 720)
        while time.time() < wait_to: time.sleep(20)
    stop.set()
    finish(data, path, hd, lock)

def finish(data, path, hd, lock, publish=False):
    """結果（締切から10分以上たったレース）を取り、保存してレポートを作る。publish=True なら途中でもリポジトリに上げる（12/16夜：アプリの「今日」の数字を30分ごとに更新）"""
    with lock: items = list(data['races'].items())
    for key, s in items:
        if s.get('res') or time.time() < s['dl'] + 600: continue
        try:
            html = sim.get(f"{sim.BASE}/raceresult?rno={s['r']}&jcd={s['jcd']}&hd={hd}")
            res = sim.results(html)
            if res:
                with lock:
                    s['res'] = {t: list(v) for t, v in res.items()}
                    s['pay'] = ext.parse_pay(html)
                    for b in s['bets']:
                        hit = res.get(b['t'], ('', 0)); b['pay'] = hit[1] if hit[0] == b['k'] else 0
        except Exception as e:
            print('result fail', key, e, flush=True)
    with lock: txt = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    path.parent.mkdir(exist_ok=True)
    path.write_text(txt, encoding='utf-8')
    snap = json.loads(txt)
    try:
        import report; report.write(path, snap)
    except Exception as e:
        print('report fail', e, flush=True)
    try:
        import report2; report2.write(path, snap)   # 12/15：アプリと同じ判定での成績と、ルールごとの効き
    except Exception as e:
        print('report2 fail', e, flush=True)
    try:
        import drift; drift.write(path, snap)   # 12/16：1分前のズレが締切でも残っているか
    except Exception as e:
        print('drift fail', e, flush=True)
    done = sum(1 for s in snap['races'].values() if s.get('res'))
    print('saved', len(snap['races']), 'races, with results', done, flush=True)
    if publish:
        import subprocess
        g = ['git', '-c', 'user.name=ogr-live', '-c', 'user.email=ogr-live@users.noreply.github.com']
        try:
            subprocess.run(g + ['add', str(path.parent)], check=True, timeout=60)
            if subprocess.run(g + ['diff', '--cached', '--quiet']).returncode == 0: return
            subprocess.run(g + ['commit', '-q', '-m', 'オッズの差 1分前の記録（途中）'], check=True, timeout=60)
            for _ in range(4):
                if subprocess.run(g + ['pull', '-q', '--rebase', 'origin', 'odds-app'], timeout=120).returncode == 0 and subprocess.run(g + ['push', '-q', 'origin', 'HEAD:odds-app'], timeout=120).returncode == 0: break
                time.sleep(10)
            print('published', flush=True)
        except Exception as e:
            print('publish fail', e, flush=True)

if __name__ == '__main__':
    main()
