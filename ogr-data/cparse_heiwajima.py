# 平和島の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメント（前日気配）を取り出す（12/16）
# 形：1ページに1レース。「NR」の行のあと、6艇が登番「4888/群馬/36」の行を軸に縦に並ぶ。
#   「前日気配‧短評」の欄（節間成績の右）に、選手ごとの前日気配が1〜3行で入り、多くは「出足○、伸び○」で終わる。
#   その右の「寸評」（⼨/評 の欄）は記者の展開予想なので取らない。初日は前日気配が無い（寸評だけ）→ com は空。
import re, unicodedata
from collections import Counter
TOBAN = re.compile(r'(\d{4})/[^/\s]+/\d+')
RACE = re.compile(r'^\s{0,3}(\d{1,2})R(\s|$)')
DAY = re.compile(r'^(初|最終|\d)[日⽇][目⽬]?$')
DATE = re.compile(r'^\d{1,2}/\s?\d{1,2}(\s+\d{1,2})+')
M = '[◎○〇△×▲□]'
KISHA = re.compile(r'[（(]記者の[目⽬][）)]\s*(出[足⾜]\s*' + M + r'、?\s*伸び?\s*' + M + r'+(、?回り[足⾜]' + M + ')?)?')
KANA = re.compile(r'[ぁ-んァ-ヶ]')
M = '[◎○〇△×▲□]'
JP = re.compile(r'[ぁ-んァ-ヶ一-龥⺀-⿕○◎〇△×▲]')
END = re.compile(r'伸び?\s*' + M + r'+(、?\s*回り[足⾜]\s*' + M + ')?')
def _tokens(l):
    # 2つ以上の空白で区切った塊と、その始まりの位置
    return [(m.start(), m.group(0)) for m in re.finditer(r'\S+(?: \S+)*', l)]
def _col(L):
    # 前日気配の欄の左端：かなを含む塊の始まりの位置で一番多いもの（60〜100 の間）
    c = Counter(); z = Counter()
    for l in L:
        for s, w in _tokens(l):
            if w[0] in '⼨寸' and len(w) > 2: z[s] += 1
    zc = max(z, key=z.get) if z else 200   # 寸評の欄の左端
    for l in L:
        for s, w in _tokens(l):
            if 55 <= s <= zc - 8 and KANA.search(w) and len(w) >= 3 and w[0] not in '⼨寸評': c[s] += 1
    if not c: return None
    # 近い位置をまとめて数える
    best = max(c, key=lambda s: sum(v for k, v in c.items() if abs(k - s) <= 2))
    return best
def _ctext(l, C):
    for s, w in _tokens(l):
        if C - 4 <= s <= C + 4 and JP.search(w) and not re.match(r'[⼨寸評](\s|$)', w):
            t = re.split(r'\s{3,}', l[s:])[0]
            t = re.sub(r'\s*\d{1,2}\s?R$', '', t).strip()
            if re.fullmatch(r'[⼨寸評３連単予想\s]+', t): return ''
            return t
    return ''
CLS = re.compile(r'\s[AB][12]\s+(F\d?\s+|L\d?\s+)*\d\.\d\d')   # 級別・勝率の行
def _norm(s):
    s = unicodedata.normalize('NFKC', s).replace(' ', '')
    s = re.sub(r'(?<![0-9])\d{1,2}R[3連単予想]?', '', s)   # となりの「早見」欄（7R など）が混ざったもの
    s = KISHA.sub('', s).strip()   # 「（記者の目）出足○、伸び○」は記者の評価なので落とす
    if 'ぁあぃいぅう' in s: return ''   # 試し刷りの文字
    if re.search(r'記者.{0,2}の目', s): return ''
    # 同じ文が何回も繰り返されている（元のPDFのはみ出し）→ 1回分にする
    m = re.match(r'(.{6,}?伸び?[◎○〇△×▲□]+)', s)
    if m and s[m.end():].startswith(m.group(1)[:6]): s = m.group(1)
    return s
def parse(text):
    L = text.splitlines()
    C = _col(L)
    starts = [i for i, l in enumerate(L) if RACE.match(l)]
    hdr = [i for i, l in enumerate(L) if '節間成績' in l]
    out = []
    for n, i0 in enumerate(starts):
        # 始まり：NR の直前の見出し行（節間成績…）の次。優勝戦などで NR より上にコメントがはみ出すことがあるため
        h = [x for x in hdr if x < i0]
        a = h[-1] + 1 if h and (n == 0 or h[-1] > starts[n - 1]) else i0
        i1 = starts[n + 1] if n + 1 < len(starts) else len(L)
        seg = L[a:i1]
        # 次の表の見出し（選手名…）や、次のページの大会名より前で切る
        for k, l in enumerate(seg):
            if a + k <= i0: continue
            if '選⼿名' in l or '選手名' in l: seg = seg[:k]; break
            if any(DAY.match(w) for _, w in _tokens(l)) or DATE.match(l.strip()):
                # 次のページの大会名（1〜2行）も落とす
                j = k - 1
                while j > 0 and seg[j].strip() and not TOBAN.search(seg[j]) and _tokens(seg[j])[0][0] >= 60: j -= 1
                seg = seg[:j + 1]; break
        tb = [(k, TOBAN.search(l).group(1)) for k, l in enumerate(seg) if TOBAN.search(l)]
        if len(tb) != 6: continue
        race = [{'b': str(j + 1), 't': tb[j][1], 'com': ''} for j in range(6)]
        Cr = _col(seg) or C   # ページによって欄の位置がずれるので、レースごとに求める
        if Cr is not None:
            cl = [(k, _ctext(l, Cr)) for k, l in enumerate(seg)]
            cl = [(k, t) for k, t in cl if t]
            joined = ''.join(t for k, t in cl)
            # 「伸び○」で終わるかたまりが6つ → 1〜6号艇の順
            ends = [m.end() for m in END.finditer(joined)]
            if len(ends) == 6 and ends[-1] >= len(joined.rstrip()) - 1:
                prev = 0
                for j, e in enumerate(ends):
                    race[j]['com'] = _norm(joined[prev:e]); prev = e
            elif cl:
                # 予備：行の位置で、いちばん近い「級別・勝率」の行（無ければ登番の行）の艇に付ける
                cs = [k for k, l in enumerate(seg) if CLS.search(l)]
                an = cs if len(cs) == 6 else [x[0] for x in tb]
                raw = [''] * 6
                for k, t in cl:
                    j = min(range(6), key=lambda x: (abs(an[x] - k), x))
                    raw[j] += t
                for j in range(6): race[j]['com'] = _norm(raw[j])
        out.append(race)
    return out
if __name__ == '__main__':
    import gzip, sys
    R = parse(gzip.open(sys.argv[1], 'rt').read())
    print(len(R))
    for r in R[:2]:
        for b in r: print(b)
        print()
