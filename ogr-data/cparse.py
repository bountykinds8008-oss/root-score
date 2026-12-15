# 若松の予想紙（pdftotext -layout）から、レースごと・選手ごとのコメントと記者の足の評価を取り出す
import gzip, re, glob, json, sys
from pathlib import Path
Z = str.maketrans('０１２３４５６７８９／', '0123456789/')
SYM = '◎○△×'
def parse_w(text):
    L = text.splitlines(); races = []; cur = None
    i = 0
    while i < len(L):
        l = L[i]
        m = re.search(r'(\d{4}) \((\S+?)\)', l)
        if m:
            t = m.group(1)
            # コメント：その行の最後の「数字/数字」より後ろ
            tl = l.translate(Z)
            pos = [x.end() for x in re.finditer(r'\d/\d', tl)]
            com = l[pos[-1]:].strip() if pos else ''
            com = re.sub(r'^[\s\d/]+', '', com)
            # 続きの行：次の選手の行までの間で、右の方にある日本語
            j = i + 1; marks = None
            while j < len(L) and j < i + 6 and not re.search(r'\d{4} \(\S+?\)', L[j]):
                s = L[j]
                ms = re.findall(r'[◎○△×]', s)
                if len(ms) >= 3 and marks is None: marks = ms[:3]
                tail = s[95:] if len(s) > 95 else ''
                mm = re.match(r'\s*([^\s\d＝＜ー−0-9][^\s]*)', tail)
                if mm and re.search(r'[ぁ-んァ-ン一-龥]', mm.group(1)) and not re.search(r'フォーカス|3連単|進入|号艇', mm.group(1)): com += mm.group(1)
                j += 1
            if cur is None or len(cur) >= 6: cur = []; races.append(cur)
            cur.append({'t': t, 'com': com, 'ashi': marks})
        i += 1
    return [r for r in races if len(r) == 6]
if __name__ == '__main__':
    fs = sorted(glob.glob('/tmp/claude-0/hcheck/comments/wakamatsu/*/*.gz'))
    print(len(fs))
    R = parse_w(gzip.open(fs[-1], 'rt').read())
    print(len(R))
    for b in R[0] + R[1][:2]: print(b)
