# 三国の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形（2025〜2026で同じ）：1艇1行。「印 艇番 登録番号 名前 級別 … 節間成績(全角2字ずつ) 選手コメント 数字」
# ページの右半分（後半のレース）は同じ形が右へずれているだけ。
import re
ROW = re.compile(r'(?:^|\s)([1-6]) (\d{4})\s+\S.*?\s[AB][12]\s')
RES = re.compile(r'^[０-９－転欠妨失落沈エ不返ＦＬＫＳ\s]*$')
def _com(rest):
    rest = re.sub(r'\s+\d+\s*$', '', rest.rstrip())          # 行末の数字（評価点）
    segs = [s for s in re.split(r'\s{2,}', rest.strip()) if s]
    if not segs: return ''
    s = segs[-1]
    # 最後のかたまりが節間成績（全角2字×n）なら、コメントは無い
    if all(len(t) == 2 for t in s.split(' ')) and RES.match(s): return ''
    if re.search(r'\d\.\d', s): return ''                    # 数字の欄
    return s
def parse(text):
    out = []; cur = None
    for l in text.splitlines():
        m = ROW.search(l)
        if not m: continue
        b, t = m.group(1), m.group(2)
        # 級別より後ろ（勝率・成績・コメント）
        rest = l[m.end():]
        com = _com(rest)
        if b == '1' or cur is None: cur = []; out.append(cur)
        if len(cur) == int(b) - 1: cur.append({'b': b, 't': t, 'com': com})
        else: cur.append(None)
    return [r for r in out if len(r) == 6 and all(r)]
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
