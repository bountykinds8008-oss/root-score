# 浜名湖の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形：1レースずつ縦に並ぶ。「印 枠(全角) 登番 選手名 …」の6行のあと、「選手コメント」欄に「枠(全角) コメント」が6行。
#     右側に進入予想・フォーカスが同じ行に並ぶので、3つ以上の空白で切る。2024〜2026年で同じ書式。
import re
Z = str.maketrans('１２３４５６', '123456')
BOAT = re.compile(r'(?:^|\s)([１-６]) (\d{4})\s+\S')
COM = re.compile(r'(?:^|\s)([１-６]) (\S.*?)(?=\s{3,}|$)')
def parse(text):
    L = text.splitlines(); out = []; i = 0
    while i < len(L):
        m = BOAT.search(L[i])
        if not m or m.group(1) != '１': i += 1; continue
        bx = m.start(1); blk = []; j = i
        while j < len(L) and len(blk) < 6:
            m = BOAT.search(L[j])
            if m:
                if m.group(1).translate(Z) != str(len(blk) + 1): break
                blk.append(m.group(2))
            j += 1
        if len(blk) != 6: i += 1; continue
        race = [{'b': str(k + 1), 't': blk[k], 'com': ''} for k in range(6)]
        k = 0; m2 = j
        while m2 < len(L) and m2 < j + 25 and k < 6:
            s = L[m2]
            if BOAT.search(s): break
            c = COM.search(s)
            if c and c.start(1) < bx + 15 and c.group(1).translate(Z) == str(k + 1):
                race[k]['com'] = c.group(2).strip(); k += 1
            m2 += 1
        out.append(race); i = m2 if k else j
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
