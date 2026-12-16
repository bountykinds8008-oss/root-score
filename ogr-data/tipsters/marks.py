# 場の公式予想紙（ogr-history の comments/<場>/<年>/<日>.txt.gz、pdftotext -layout）から、記者の予想印（◎○▲△）を読む（12/17）
# 断られていない・締切前に出ている（前日〜当日朝の紙）・あとから書き換えられない、5年分ある予想家＝各場の担当記者
# 読み方：各行の「印 艇番 登録番号」を、横の位置で列に分け、1〜6号艇がそろったら1レース。どのレースかは6人の登録番号で K ファイルと照合
import re, gzip, sys
from pathlib import Path
OG = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(OG))
import kfile
VJ = {'kiryu': '01', 'toda': '02', 'edogawa': '03', 'heiwajima': '04', 'tamagawa': '05', 'hamanako': '06', 'gamagori': '07', 'tokoname': '08',
      'tsu': '09', 'mikuni': '10', 'biwako': '11', 'suminoe': '12', 'amagasaki': '13', 'naruto': '14', 'marugame': '15', 'kojima': '16',
      'miyajima': '17', 'tokuyama': '18', 'shimonoseki': '19', 'wakamatsu': '20', 'ashiya': '21', 'fukuoka': '22', 'karatsu': '23', 'omura': '24'}
Z = str.maketrans('０１２３４５６７８９', '0123456789')
ROW = re.compile(r'(?:([◎○〇▲△☆注×])\s{0,6})?(?<![\d.])([1-6])\s{1,6}(\d{4})(?=\s)')
def races(text):
    """[(印の辞書 {艇: 印}, [6人の登録番号])]"""
    cols = []   # 列：{'x': 位置, 'b': [(艇, 登番, 印)]}
    out = []
    for line in text.translate(Z).splitlines():
        for m in ROW.finditer(line):
            b, t, mk = m.group(2), m.group(3), (m.group(1) or '').replace('〇', '○')
            x = m.start(2)
            best = None
            for c in cols:
                if len(c['b']) == int(b) - 1 and abs(c['x'] - x) <= 12 and (best is None or abs(c['x'] - x) < abs(best['x'] - x)): best = c
            if b == '1' and best is None:
                best = {'x': x, 'b': []}; cols.append(best)
            if best is None: continue
            best['b'].append((b, t, mk)); best['x'] = x
            if len(best['b']) == 6:
                out.append(({bb: mm for bb, tt, mm in best['b'] if mm}, [tt for bb, tt, mm in best['b']])); cols.remove(best)
        cols = [c for c in cols if c['b']]
    return out
MB = re.compile(r'([◎○〇▲△☆注×Ｘ])\s{0,6}([1-6])(?=\s)')
TB = re.compile(r'(?<![\d.])(\d{4})(?![\d.])')
def triples(text):
    """(行, 印, 艇, 登番)：同じ行に登番があればそれ、なければ上下2行で横の位置が近い登番"""
    L = text.translate(Z).splitlines(); out = []
    for i, line in enumerate(L):
        for m in MB.finditer(line):
            mk = m.group(1).replace('〇', '○').replace('Ｘ', '×'); b = m.group(2); x = m.start(2)
            cand = []
            for j in range(max(0, i - 2), min(len(L), i + 3)):
                for t in TB.finditer(L[j]):
                    if 2000 <= int(t.group(1)) <= 5999:
                        dx = t.start() - x
                        if -4 <= dx <= 30 and (j == i or abs(dx) <= 20): cand.append((abs(j - i) * 10 + abs(dx), t.group(1)))
            if cand: out.append((i, mk, b, min(cand)[1]))
    return out
def day_marks(venue, day, text):
    f = OG / 'official/K' / f'K{day[2:]}.txt'
    if not f.exists(): return {}
    jcd = VJ[venue]; T = triples(text); idx = {}
    for i, mk, b, t in T: idx.setdefault((b, t), []).append((i, mk))
    out = {}
    for r in kfile.load(f):
        if r['j'] != jcd: continue
        got = {}
        for b, x in r['boats'].items():
            c = idx.get((b, x['toban']))
            if c: got[b] = c
        if len(got) < 2: continue
        lines = sorted(i for c in got.values() for i, _ in c); med = lines[len(lines) // 2]
        mk = {b: min(c, key=lambda y: abs(y[0] - med))[1] for b, c in got.items()}
        if '◎' in mk.values(): out[(jcd, r['r'])] = mk
    return out
def day_marks_old(venue, day, text):
    """{(場, R): {艇: 印}}：K ファイルの6人と同じ並びのレースだけ"""
    f = OG / 'official/K' / f'K{day[2:]}.txt'
    if not f.exists(): return {}
    jcd = VJ[venue]; K = {}
    for r in kfile.load(f):
        if r['j'] == jcd: K[tuple(r['boats'][b]['toban'] for b in '123456' if b in r['boats']) if isinstance(r['boats'], dict) else None] = r['r']
    out = {}
    for mk, ts in races(text):
        r = K.get(tuple(ts))
        if r and mk: out[(jcd, r)] = mk
    return out
if __name__ == '__main__':
    v, f = sys.argv[1], sys.argv[2]
    d = Path(f).name[:8]
    R = races(gzip.open(f, 'rt').read()); print('races', len(R), R[:2])
    print(day_marks(v, d, gzip.open(f, 'rt').read()))
