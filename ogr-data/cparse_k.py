# 唐津の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形：1段に2レースが左右に並ぶ。6艇の行のあとに、1〜6号艇の順でコメントが6行（左のレース・右のレースが同じ行に並ぶ）
import re
BOAT = re.compile(r'(?:^|\s)([1-6])\s+(\d{4})\s+\S')
JP = re.compile(r'[ぁ-んァ-ン一-龥]')
def _rows(l):
    # 1行の中の「艇番 登録番号」の組と、その位置
    return [(m.start(1), m.group(1), m.group(2)) for m in BOAT.finditer(l) if re.search(r'[AB][12]', l[m.end():m.end() + 30])]
def parse_k(text):
    L = text.splitlines(); out = []; i = 0
    while i < len(L):
        # 6行の艇の行（空行をはさむ）を集める
        blk = []; j = i
        while j < len(L) and len(blk) < 6:
            r = _rows(L[j])
            if r:
                if r[0][1] != str(len(blk) + 1): break
                blk.append(r)
            elif L[j].strip() and blk: break
            j += 1
        if len(blk) == 6 and all(len(b) == len(blk[0]) for b in blk) and len(blk[0]) in (1, 2):
            n = len(blk[0])
            mid = blk[0][1][0] - 8 if n == 2 else 10 ** 6
            races = [[{'b': str(k + 1), 't': blk[k][c][2], 'com': ''} for k in range(6)] for c in range(n)]
            # 続く6行がコメント
            k = 0; m = j
            while m < len(L) and k < 6:
                s = L[m]
                if not s.strip(): m += 1; continue
                for x in re.finditer(r'\S+', s):
                    w = x.group(0)
                    if not JP.search(w) or re.search(r'[＝/%]', w): continue
                    c = 0 if x.start() < mid else 1
                    if c < n and not races[c][k]['com']: races[c][k]['com'] = w
                k += 1; m += 1
            out += races; i = m
        else:
            i = max(i + 1, j if not blk else i + 1)
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse_k(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:3]:
        for b in r: print(b)
        print()
