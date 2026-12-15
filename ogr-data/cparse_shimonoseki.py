# 下関の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形：1艇が3〜4行のかたまり。先頭行に「登録番号（支部）」、その下の行に「印 艇番 名前」、
#     「○ ○ ○ 節間成績(全角) コメント 数字 [買い目]」の行がある。
#   〜2025：コメントは成績の行の右に1行（15字前後）。
#   2026〜：コメントが長くなり、成績の右の欄に2〜3行に折り返して、かたまりの中の上下の行にまたがる。
#   ページ後半のレースは同じ形が右へずれている（列は登録番号の位置からの相対で見る）。
import re
TOBAN = re.compile(r'(\d{4})（[^）]+）')
JP = re.compile(r'[ぁ-んァ-ヶ一-龥]')
RESCH = set('０１２３４５６７８９－転欠妨失落沈エ不返ＦＬＫＳ')
def _segs(l, c0):
    # 行の中の、登録番号の列より十分右にあるコメントのかたまり
    out = []
    for m in re.finditer(r'\S+(?: \S+)*', l):
        s = m.group(0)
        if m.start() < c0 + 25: continue
        if re.search(r'[＝]|\d/\d|^[\d.\s]+$', s): continue
        if not JP.search(s) and s not in ('。', '、'): continue
        if all(ch in RESCH or ch == ' ' for ch in s): continue        # 節間成績
        out.append(s)
    return out
def _clean(s):
    s = re.sub(r'^[◎○△ ]+', '', s)                          # 足の印
    s = re.sub(r'^[０-９－転欠妨失落沈エ不返ＦＬＫＳ]{6,}\s+', '', s)   # 成績の後ろに1空白で続いたとき
    s = re.sub(r'\s+\d+$', '', s)
    return s.strip()
def parse(text):
    L = text.splitlines()
    idx = [(i, m) for i, l in enumerate(L) for m in [TOBAN.search(l)] if m]
    out = []; cur = None
    for k, (i, m) in enumerate(idx):
        end = idx[k + 1][0] if k + 1 < len(idx) else min(len(L), i + 8)
        c0 = m.start()
        # 艇番：登録番号の行の次の数行のうち「印 艇番」の形
        b = None
        for j in range(i + 1, min(end, i + 4)):
            mb = [x for x in re.finditer(r'(?<!\S)([1-6])(?=\s|$)', L[j]) if c0 - 9 <= x.start() < c0]
            if mb: b = mb[0].group(1); break
        # コメント：かたまりの中で、まとめの寸評（左端から始まる長い文）より前まで
        parts = []
        for j in range(i, end):
            st = len(L[j]) - len(L[j].lstrip())
            if j > i and st < c0 and len(JP.findall(L[j][:c0 + 25])) >= 15:
                break                                            # 記者の寸評の行
            parts += _segs(L[j], c0)
        com = ''.join(_clean(p) for p in parts)
        if re.fullmatch(r'コメント取れず。?', com): com = ''
        if b is None: cur = None; continue
        if b == '1': cur = []; out.append(cur)
        if cur is None: continue
        if len(cur) == int(b) - 1: cur.append({'b': b, 't': m.group(1), 'com': com})
        else: cur.append(None)
    return [r for r in out if len(r) == 6 and all(r)]
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:int(sys.argv[2]) if len(sys.argv) > 2 else 2]:
        for b in r: print(b)
        print()
