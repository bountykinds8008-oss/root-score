# 児島の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメント（選手コメント欄）を取り出す（12/16）
# 形：1レースごとに「NR ▶ 番組名」→見出し→6艇の行「1 4650 中山 雄太 A1 .14 6.50 …」。
#   行の右の「選手コメント」欄に選手の談話が入る。長いと2行（まれに3行）に折り返し、
#   1行目は艇の行の1つ上、続きが艇の行に入る（縦に真ん中そろえ）。その右の「早見」（7R など）は取らない。
#   6艇の下の「展開予想／展望予想」は記者の予想なので取らない。
import re, unicodedata
from collections import Counter
BOAT = re.compile(r'^\s{0,3}([1-6])\s+(\d{4})\s+\S')
RACE = re.compile(r'^\s{0,4}(\d{1,2})R\s')
STOP = re.compile(r'2連単|進入予想|進⼊予想|フォーカス')
JP = re.compile(r'[ぁ-んァ-ヶ一-龥⺀-⿕々〆ー]')
KANA = re.compile(r'[ぁ-んァ-ヶ]')
def _tokens(l):
    return [(m.start(), m.group(0)) for m in re.finditer(r'\S+(?: \S+)*', l)]
def _col(rows):
    # コメント欄の左端：艇の行と、その間の行で、かなを含む塊の始まりの位置で一番多いもの
    c = Counter()
    for l in rows:
        for s, w in _tokens(l):
            if s >= 60 and KANA.search(w) and len(w) >= 3: c[s] += 1
    if not c: return None
    return max(c, key=lambda s: (sum(v for k, v in c.items() if abs(k - s) <= 2), -s))
def _ctext(l, C):
    for s, w in _tokens(l):
        if C - 5 <= s <= C + 5 and (JP.search(w) or re.search(r'[。、…!?！？]', w)):
            t = re.split(r'\s{4,}', l[s:])[0]
            t = re.sub(r'\s*\d{1,2}\s?R$', '', t).strip()
            return t
    return ''
def _norm(s):
    s = unicodedata.normalize('NFKC', s).replace(' ', '').strip()
    if re.fullmatch(r'※?コメントなし.?', s): return ''
    if re.search(r'記者.{0,2}の目', s): return ''   # 選手が不在などで記者が書いたもの（【記者の目】…）は取らない
    return s
def parse(text):
    L = text.splitlines()
    # 見出し（勝率…の行）ごとに1レース。NR の行は崩れていることがあるので使わない
    hdr = [i for i, l in enumerate(L) if '勝率' in l and '2連率' in l]
    hdr = [h for x, h in enumerate(hdr) if x + 1 == len(hdr) or hdr[x + 1] - h > 3]
    out = []
    for n, h in enumerate(hdr):
        nxt = hdr[n + 1] if n + 1 < len(hdr) else len(L)
        e = next((k for k in range(h + 1, nxt) if STOP.search(L[k])), nxt)
        seg = L[h + 1:e]
        bl = [(k, BOAT.match(l)) for k, l in enumerate(seg) if BOAT.match(l)]
        if [m.group(1) for k, m in bl] != list('123456'): continue
        race = [{'b': m.group(1), 't': m.group(2), 'com': ''} for k, m in bl]
        C = _col(seg)
        if C is None: out.append(race); continue
        bk = [k for k, m in bl]
        txt = {k: _ctext(l, C) for k, l in enumerate(seg)}
        # 艇の行が2行に割れている（下の行に数字の続きとコメント）ときは、下の行を艇の行とみる
        for j, k in enumerate(bk):
            if not txt[k] and k + 1 < len(seg) and k + 1 not in bk and txt[k + 1] and \
                    any(s < C - 5 for s, w in _tokens(seg[k + 1])):
                bk[j] = k + 1
        # 艇の行のコメント
        raw = [[txt[k]] for k in bk]
        # 艇の行の間の行：上の艇の続き（下）と下の艇の頭（上）に分ける。ふつうは1行で下の艇の頭。
        # 2行あれば1行目は上の艇の続き（3行の折り返し）。下の艇の行が空なら、間の行は上の艇の続き。
        for j in range(7):
            lo = bk[j - 1] if j > 0 else -1
            hi = bk[j] if j < 6 else len(seg)
            mids = [txt[k] for k in range(lo + 1, hi) if txt[k]]
            if not mids: continue
            if j == 0: raw[0] = mids + raw[0]; continue
            if j == 6: raw[5] = raw[5] + mids; continue
            below = []
            while len(mids) > 1:
                below.append(mids.pop(0))
            if mids and not txt[bk[j]]:
                below.append(mids.pop(0))
            raw[j - 1] = raw[j - 1] + below
            raw[j] = mids + raw[j]
        for j in range(6): race[j]['com'] = _norm(''.join(raw[j]))
        out.append(race)
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
