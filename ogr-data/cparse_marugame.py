# 丸亀の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメント（選手コメント欄）を取り出す（12/16）
# 形：1レースごとに「予選／一般…  締切時刻 15:25」→（1R目だけ見出し）→6艇。レース番号は紙面に無く、上から順。
#   艇の行は「◎ 1 3895 堀本 裕也 B1 …」の1行のことも、「    1」「        4681 太田 潮 B1 …」や
#   「    2 4111 奥田」「(名) 誠 B1 …」のように2行に割れることもある。
#   右の「選手コメント」欄に選手の談話が2行ほどで入る（1行目は艇番の行の下の行、続きが数字の行）。右端の数字は早見。
#   6艇の下の「フォーカス／展望」は記者の予想なので取らない。
import re, unicodedata
from collections import Counter
NUM = re.compile(r'^\s{0,8}(?:[◎○△▲×Ｘ注☆]\s+)?([1-6])(?:\s+(\d{4}))?(?:\s|$)')
TB = re.compile(r'^\s{0,14}(\d{4})\s+\S')
STOP = re.compile(r'フォーカス|展望|自信度')
JP = re.compile(r'[ぁ-んァ-ヶ一-龥⺀-⿕々〆]')
KANA = re.compile(r'[ぁ-んァ-ヶ]')
def _tokens(l):
    return [(m.start(), m.group(0)) for m in re.finditer(r'\S+(?: \S+)*', l)]
def _col(rows):
    c = Counter()
    for l in rows:
        for s, w in _tokens(l):
            if s >= 70 and KANA.search(w) and len(w) >= 3: c[s] += 1
    if not c: return None
    return max(c, key=lambda s: (sum(v for k, v in c.items() if abs(k - s) <= 2), -s))
def _ctext(l, C):
    for s, w in _tokens(l):
        if C - 5 <= s <= C + 6 and (JP.search(w) or re.search(r'[。、…!?！？]', w)):
            t = re.split(r'\s{4,}', l[s:])[0]
            return re.sub(r'\s+\d{1,2}$', '', t).strip()   # 右端の早見（数字）
    return ''
def _norm(s):
    s = unicodedata.normalize('NFKC', s).replace(' ', '').strip()
    s = re.sub(r'(?<=[。!?」)])\d{1,2}$', '', s)
    if re.search(r'記者.{0,2}の目', s): return ''
    # 試し刷り（「1111」「ほりもと前日」「テスト0203」「興津コメント」「1/16コメント前日:1/17入力」など）
    if re.fullmatch(r'[\da-zA-Z\s]*|(.)\1{3,}|ほりもと.*|.*前日', s) or re.search(r'テスト|コメント|入力', s): return ''
    if re.fullmatch(r'[ぁ-ん]{2,5}|[ァ-ヶ]{2,10}|[一-龥々]{1,4}|前日.{0,5}', s): return ''   # 名前・よみだけ
    return s
def parse(text):
    L = text.splitlines()
    hdr = [i for i, l in enumerate(L) if '締切時刻' in l]
    out = []
    for n, h in enumerate(hdr):
        nxt = hdr[n + 1] if n + 1 < len(hdr) else len(L)
        e = next((k for k in range(h + 1, nxt) if STOP.search(L[k])), nxt)
        seg = L[h + 1:e]
        # 見出し（ST/勝率…）があればそのあとから
        hh = [k for k, l in enumerate(seg[:4]) if '勝率' in l and '2連率' in l]
        if hh: seg = seg[hh[-1] + 1:]
        # 艇番の行と登番
        boats = []   # [艇番, 行, 登番]
        for k, l in enumerate(seg):
            m = NUM.match(l)
            if m and (not boats or int(m.group(1)) == len(boats) + 1) and len(boats) < 6:
                boats.append([m.group(1), k, m.group(2)]); continue
            if boats and boats[-1][2] is None:
                t = TB.match(l)
                if t: boats[-1][2] = t.group(1)
        if [b[0] for b in boats] != list('123456') or any(b[2] is None for b in boats): continue
        race = [{'b': b[0], 't': b[2], 'com': ''} for b in boats]
        C = _col(seg)
        if C is not None:
            for j in range(6):
                lo = boats[j][1]; hi = boats[j + 1][1] if j < 5 else len(seg)
                race[j]['com'] = _norm(''.join(_ctext(seg[k], C) for k in range(lo, hi)))
        out.append(race)
    # 同じ文が3人以上に付いている日は、ひな形・試し刷り（2024年初め）なので空にする
    who = {}
    for r in out:
        for b in r:
            if b['com']: who.setdefault(b['com'], set()).add(b['t'])
    for r in out:
        for b in r:
            if b['com'] and len(who[b['com']]) >= 3: b['com'] = ''
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
