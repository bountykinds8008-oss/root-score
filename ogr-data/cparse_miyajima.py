# 宮島の予想紙（デイリーPDF新聞, pdftotext -layout）から、レースごと・選手ごとのコメントを取り出す（12/16）
# 形（2025〜2026で同じ）：1艇が4〜6行のかたまり。「(期) 級別 年齢 …」の行、「登録番号 名前 … 支部」の行、
#   「○ ○ ○ モーター番号」の行。選手コメントは右端の欄に2行（18字前後で折り返し）で、かたまりの上下の行にまたがる。
#   コメント欄の左には早見の数字、右には事故率（0.12 など）がつくことがある。
#   2026年の後半からは節間成績の数字が同じ行の左側に並ぶ。6艇のあと「進入 … 展開予想」の行でレースが終わる。
#   選手が来ていない日（開催のない日）は枠だけの空の紙（艇の行が無い）。
import re
CLS = re.compile(r'(?<![A-Za-z])[AB][12]\s+\d{2}\s')
# 登録番号：後ろに名前（漢字・かな）、または「体重 支部」、または級別、または行末
TOBAN = re.compile(r'(?:^|\s)([2-9]\d{3})(?:\s+(?=[ぁ-んァ-ヶ一-龥々]|\d\d\s+[ぁ-んァ-ヶ一-龥]|[AB][12]\s)|\s*$)')
JP = re.compile(r'[ぁ-んァ-ヶ一-龥]')
RESCH = set('転欠妨失落沈エ不返ＦＬＫＳ')
def _segs(l, c0):
    out = []
    for m in re.finditer(r'\S+(?: \S+)*', l):
        if m.end() <= c0: continue
        s = l[max(m.start(), c0):m.end()].strip()
        if not s: continue
        # 左から続いた節間成績（.13 2 / 転 など）と早見の数字
        s = re.sub(r'^(?:(?:\d{0,2}\.\d\d|\d{1,2}|[転欠妨失落沈エ不返ＦＬＫＳ＿_])\s+)+', '', s)
        s = re.sub(r'\s+\d?\.\d+$', '', s)                   # 事故率
        if not JP.search(s) and s not in ('。', '、'): continue
        if len([c for c in s if JP.match(c) and c not in RESCH]) == 0 and s not in ('。', '、'): continue
        out.append(s)
    return out
def parse(text):
    L = text.splitlines(); out = []
    c0 = None; i = 0
    boats = []                                               # 今のレースの [(級別の行, 登録番号)]
    def flush(endline):
        if len(boats) != 6: return
        P = []
        for k, (s, t) in enumerate(boats):
            e = boats[k + 1][0] if k < 5 else endline
            parts = []
            for j in range(s, e): parts += _segs(L[j], c0)
            P.append(parts)
        for k in range(1, 6):
            # まれに前の艇のコメントの終わり（「け。」など）が次の艇の行に落ちる → 前の艇へ戻す
            if len(P[k]) >= 2 and len(P[k][0]) <= 4 and P[k][0].endswith('。') and P[k - 1] and not P[k - 1][-1].endswith('。'):
                P[k - 1].append(P[k].pop(0))
        race = []
        for k, (s, t) in enumerate(boats):
            parts = P[k]
            # まれに2行目が1行目より上に置かれる：「す。」「伸びは…ないで」→ 入れ替える
            if len(parts) == 2 and parts[0].endswith('。') and not parts[1].endswith('。') and len(parts[0]) < len(parts[1]):
                parts = parts[::-1]
            race.append({'b': str(k + 1), 't': t, 'com': ''.join(parts).strip()})
        out.append(race)
    pend = None                                              # 級別の行で、まだ登録番号が見つかっていないもの
    for i, l in enumerate(L):
        if '選手コメント' in l and '初日' in l:
            c0 = l.index('初日'); boats = []; pend = None; continue
        if c0 is None: continue
        if re.match(r'^\s*進入', l):
            flush(i); boats = []; pend = None; continue
        if CLS.search(l[:c0]):
            pend = i
        ms = list(TOBAN.finditer(l[:c0]))                    # 「1200 m」の距離より右にある方
        if ms and pend is not None and i - pend <= 4:
            boats.append((pend, ms[-1].group(1))); pend = None
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:int(sys.argv[2]) if len(sys.argv) > 2 else 2]:
        for b in r: print(b)
        print()
