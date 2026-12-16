# 予想家の投稿から「どのレースに、どの目を、締切前に出したか」を読み取る（12/17）
# 決まり：結果・的中・回収率の報告の投稿は使わない。締切前に出したと確かめられた予想だけ使う
#   締切が書いてあればその時刻より前、書いていなければ前の日か当日8時前の投稿だけ
import re, json, unicodedata, itertools, datetime as dt
from pathlib import Path
ROOT = Path(__file__).resolve().parent
VEN = {'桐生': '01', '戸田': '02', '江戸川': '03', '平和島': '04', '多摩川': '05', '浜名湖': '06', '蒲郡': '07', '常滑': '08', '津': '09', '三国': '10',
       'びわこ': '11', '琵琶湖': '11', '住之江': '12', '尼崎': '13', '鳴門': '14', '丸亀': '15', '児島': '16', '宮島': '17', '徳山': '18', '下関': '19',
       '若松': '20', '芦屋': '21', '福岡': '22', '唐津': '23', '大村': '24'}
VRE = '|'.join(sorted(VEN, key=len, reverse=True))
RESULT = re.compile(r'結果|答え合わせ|振り返り|アーカイブ|払い?戻し|収支|㊗|🎯|的中しました|回収¥|全文公開')
TOK = re.compile(rf'(?P<v>{VRE})|(?P<r>(?<![\d.])(?:1[0-2]|[1-9])\s?[RＲ](?![a-zA-Z]))|(?P<dl>(?:〆|締切|締め切り|しめきり)\s?(?P<h1>\d{{1,2}})[:：時](?P<m1>\d{{2}})|(?P<h2>\d{{1,2}})[:：時](?P<m2>\d{{2}})分?\s?(?:〆|締切|締め))|'
                 r'(?P<t>(?<![\d.:/])(?:[1-6]{1,6}|全)(?:[-=](?:[1-6]{1,6}|全)){1,2}(?![\d.:/%円倍]))|(?P<box>(?<![\d.])[1-6]{3,6}\s?(?:箱|BOX|ボックス))')
def norm(s):
    s = unicodedata.normalize('NFKC', s or '')
    return s.replace('→', '-').replace('ー', '-').replace('−', '-').replace('－', '-').replace('〜', '-').replace('＝', '=')
def expand(t):
    parts = re.split(r'[-=]', t); seps = re.findall(r'[-=]', t)
    sets = [set('123456') if p == '全' else set(p) for p in parts]
    out = set()
    if len(parts) == 2:
        typ = '2連複' if seps[0] == '=' else '2連単'
        for a in sets[0]:
            for b in sets[1]:
                if a != b: out.add('='.join(sorted((a, b))) if typ == '2連複' else f'{a}-{b}')
        return typ, out
    if seps == ['=', '=']:
        for a in sets[0]:
            for b in sets[1]:
                for c in sets[2]:
                    if len({a, b, c}) == 3: out.add('='.join(sorted((a, b, c))))
        return '3連複', out
    for a in sets[0]:
        for b in sets[1]:
            for c in sets[2]:
                if len({a, b, c}) < 3: continue
                out.add(f'{a}-{b}-{c}')
                if seps[0] == '=': out.add(f'{b}-{a}-{c}')
                if seps[1] == '=': out.add(f'{a}-{c}-{b}')
    return '3連単', out
def target_date(txt, pub):
    m = re.search(r'(?<!\d)(1[0-2]|[1-9])[/月](3[01]|[12]\d|[1-9])日?', txt)
    if not m: return pub.date()
    mo, d = int(m.group(1)), int(m.group(2)); y = pub.year + (1 if (pub.month == 12 and mo == 1) else 0)
    try: return dt.date(y, mo, d)
    except ValueError: return pub.date()
def parse(post):
    # 12/17：記事はあとから書き足されることがある（レース後に買い目や結果を足す人がいる）。だから「こちらが読んだ時刻」で判定し、その時点で読めた中身だけ使う
    #   ページを読んだ時刻（page_got）があればページの中身、なければRSSで読んだ時刻（got）の本文
    use_page = bool(post.get('page')) and post.get('page_got')
    body = norm(post['page'] if use_page else (post.get('body') or '')); title = norm(post.get('title'))
    if RESULT.search(title) or re.search(r'レースが終わりました|着順は', body): return []
    pub = dt.datetime.fromisoformat(post['page_got'] if use_page else post['got'])
    txt = title + ' ' + body
    pubo = dt.datetime.fromisoformat(post['pub'])   # 投稿された時刻（どの日のレースの予想かは、これと本文の日付で決める）
    day = target_date(txt, pubo)
    if (day - pubo.date()).days not in (0, 1): return []
    cur = {'v': None, 'r': None, 'dl': None}; picks = {}
    for m in TOK.finditer(txt):
        if m.group('v'): cur = {'v': VEN[m.group('v')], 'r': None, 'dl': None}
        elif m.group('r'):
            cur = {**cur, 'r': int(re.sub(r'\D', '', m.group('r'))), 'dl': None}
            t2 = re.match(r'\s?/?\s?(\d{1,2})[:：](\d{2})(?!\d)', txt[m.end():m.end() + 8])   # 「11R 20:04」「3R9:38」：Rのすぐ後の時刻は締切
            if t2 and 7 <= int(t2.group(1)) <= 23: cur['dl'] = (int(t2.group(1)), int(t2.group(2)))
        elif m.group('dl'):
            h, mi = (m.group('h1'), m.group('m1')) if m.group('h1') else (m.group('h2'), m.group('m2'))
            if 7 <= int(h) <= 22: cur = {**cur, 'dl': (int(h), int(mi))}
            k = (cur['v'], cur['r'])
            if k in picks and cur['dl']: picks[k]['dl'] = cur['dl']
        elif (m.group('t') or m.group('box')) and cur['v'] and cur['r']:
            if re.match(r'\s*[\d,]{3,}\s?円', txt[m.end():m.end() + 16]): continue   # 12/17「6-1-3 20,660円」＝結果（答え合わせ）なので予想ではない
            k = (cur['v'], cur['r']); p = picks.setdefault(k, {'dl': cur['dl'], 't': {}})
            if m.group('box'):
                ds = re.sub(r'\D', '', m.group('box')); typ = '3連単'; combos = {'-'.join(x) for x in itertools.permutations(ds, 3)}
            else: typ, combos = expand(m.group('t'))
            p['t'].setdefault(typ, set()).update(combos)
    out = []
    for (v, r), p in picks.items():
        if not p['t']: continue
        if p['dl']:
            ok = pub < dt.datetime(day.year, day.month, day.day, *p['dl'], tzinfo=pub.tzinfo)
        else:
            ok = pub.date() < day or (pub.date() == day and pub.hour < 8)
        nd = False
        if not ok:
            if pub.date() != day: continue
            nd = True   # 当日8時以降に読んだ、締切の書いていない予想：本番記録の締切時刻と比べて score.py で決める
        for typ, cs in p['t'].items():
            if len(cs) > 60: continue   # 「全」だらけなど、予想と言えないほど多い目は除く
            out.append({'who': f"{post['src']}/{post['id']}", 'day': day.strftime('%Y%m%d'), 'jcd': v, 'r': r, 'type': typ, 'combos': sorted(cs), 'pub': post['pub'], 'seen': pub.isoformat(), 'needdl': nd, 'link': post['link']})
    return out
def all_picks():
    P = []
    for f in sorted((ROOT / 'posts').glob('*.jsonl')):
        for l in f.read_text(encoding='utf-8').splitlines():
            if l.strip(): P.extend(parse(json.loads(l)))
    # 同じ人・同じレース・同じ券種は1つにまとめる（あとから出した分も締切前なら足す）
    M = {}
    for p in P:
        k = (p['who'], p['day'], p['jcd'], p['r'], p['type'], p['needdl'])
        if k in M: M[k]['combos'] = sorted(set(M[k]['combos']) | set(p['combos']))
        else: M[k] = p
    return list(M.values())
if __name__ == '__main__':
    import collections
    A = all_picks(); print('予想', len(A), collections.Counter(a['who'] for a in A).most_common())
    for a in A[:8]: print(a)
