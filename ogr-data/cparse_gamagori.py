# 蒲郡の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形：1ページに左右2列、1段に2レース（左＝1R/2R/3R…、右＝4R/5R/6R…）。表の文字は縦にばらけて混ざる。
#     登録番号は載っていない（「枠 姓 名」だけ）。コメント欄は「枠 姓 コメント」で左右に並ぶ。2024〜2026年で同じ書式。
# 登録番号は、公式の成績ファイル（official/K）の選手名（空白を除いた姓名）→登番の表で引く。同名が複数いれば引かない。
import re, glob
from pathlib import Path
KDIR = Path(__file__).resolve().parent / 'official' / 'K'
JP = r'[一-龥々〆ヶぁ-んァ-ヶー髙﨑德濵𠮷]'
NAME = re.compile(r'(?<!\S)([1-6]) {1,6}(' + JP + r'{1,6})(?: (' + JP + r'{1,5}))?(?=\s+[AB][12](?:\s|$)|\s*$)')
COM = re.compile(r'(?<!\S)([1-6]) +(' + JP + r'{1,6}) +(\S.*?)(?=\s{3,}|$)')
RNO = re.compile(r'(?<!\S)(\d{1,2}) ?R(?=\s|$)')
HEAD = re.compile(r'出走回数')
NORM = str.maketrans({'髙': '高', '﨑': '崎', '德': '徳', '濵': '浜', '𠮷': '吉', '邊': '辺', '邉': '辺', '嶋': '島', '槇': '槙'})
ROW = re.compile(r'^\s+\S{1,3}\s+[1-6]\s+(\d{4})\s(.+?)\s+\d+\s+\d+\s')
_ND = None
def names():
    # 姓名（空白なし）→ 登番の集合
    global _ND
    if _ND is None:
        nd = {}
        for f in sorted(glob.glob(str(KDIR / 'K*.txt'))):
            for l in open(f, encoding='utf-8', errors='replace'):
                m = ROW.match(l)
                if m: nd.setdefault(re.sub(r'\s', '', m.group(2)).translate(NORM), set()).add(m.group(1))
        _ND = nd
    return _ND
def toban(sei, mei):
    nd = names(); full = (sei + mei).translate(NORM)
    s = nd.get(full)
    if not s:  # Kの名前欄が切れている場合
        s = set().union(*[v for k, v in nd.items() if len(k) >= 4 and full.startswith(k)] or [set()])
    return next(iter(s)) if s and len(s) == 1 else ''
def parse(text):
    L = text.splitlines(); out = []
    # 「出走回数」の見出し行で段を区切る
    heads = [i for i, l in enumerate(L) if HEAD.search(l) and '予' in l] + [len(L)]
    for h, nxt in zip(heads, heads[1:]):
        hl = L[h]; ps = [m.start() for m in re.finditer('予', hl)]
        mid = ps[1] - 10 if len(ps) >= 2 else 10 ** 6
        side = {0: {'r': None, 'n': {}, 'c': {}}, 1: {'r': None, 'n': {}, 'c': {}}}
        incom = False
        for l in L[h + 1:nxt]:
            for m in RNO.finditer(l):
                c = int(m.start() >= mid)
                if side[c]['r'] is None: side[c]['r'] = int(m.group(1))
            if 'レース展望' in l: incom = True; continue
            for m in (COM.finditer(l) if incom else ()):
                c = int(m.start() >= mid)
                side[c]['c'].setdefault(m.group(1), (m.group(2), m.group(3).strip()))
            for m in NAME.finditer(l):
                c = int(m.start() >= mid)
                if m.group(1) in side[c]['n'] or not toban(m.group(2), m.group(3) or ''): continue  # 「発売」などを除く
                side[c]['n'].setdefault(m.group(1), (m.group(2), m.group(3) or ''))
        for c in (0, 1):
            s = side[c]
            if len(s['n']) != 6: continue
            race = []
            for b in '123456':
                sei, mei = s['n'][b]
                com = ''
                if b in s['c']:
                    cs, cc = s['c'][b]
                    if cs[:1] == sei[:1]: com = cc  # 姓の頭が合うときだけ
                race.append({'b': b, 't': toban(sei, mei), 'com': com, 'name': (sei + ' ' + mei).strip(), 'r': s['r']})
            if all(x['t'] for x in race): out.append(race)
    out.sort(key=lambda r: r[0]['r'] or 0)
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
