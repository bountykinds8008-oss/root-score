# 福岡の予想紙（pdftotext -layout）から選手コメントを取り出す（12/16）
# 形：レースごとの表は無く、その日に出る選手の一覧（登番・選手名・選手コメント・出足/まわり足/伸足の印）が1表だけある。
#     2021〜2026年で書式は同じ（2022年初めはまわり足の印が「－」の日がある）。
# そのため、レースの組（6人）は公式の成績ファイル（K）から作る：parse(text, ymd) で ymd='YYYYMMDD' を渡す。
#   ymd を渡さないときは players(text) と同じく {登番: コメント} を返す。
import re
from pathlib import Path
ROW = re.compile(r'^\s*(\d{4})\s+(\S+)\s+(.*)$')
MARK = re.compile(r'(?:\s+[◎○△×－\-ー−]){1,3}\s*$')
KDIR = Path(__file__).resolve().parent / 'official' / 'K'
JCD = '22'
def players(text):
    out = {}
    for l in text.splitlines():
        m = ROW.match(l)
        if not m: continue
        t, name, rest = m.groups()
        com = MARK.sub('', ' ' + rest).strip()
        if re.fullmatch(r'[◎○△×－\-ー−\s]*', com): com = ''
        out[t] = com
    return out
def parse(text, ymd=None):
    P = players(text)
    if ymd is None: return P
    from kfile import load
    kp = KDIR / f'K{ymd[2:]}.txt'
    if not kp.exists(): return []
    out = []
    for r in load(kp):
        if r['j'] != JCD or len(r['boats']) != 6: continue
        race = [{'b': b, 't': r['boats'][b]['toban'], 'com': P.get(r['boats'][b]['toban'], '')} for b in sorted(r['boats'])]
        # 予想紙の一覧に6人の半分も載っていないレースは出さない（別の日の紙など）
        if sum(x['t'] in P for x in race) < 4: continue
        out.append(race)
    return out
if __name__ == '__main__':
    import gzip, sys
    f = sys.argv[1]; ymd = re.search(r'(\d{8})', f).group(1)
    R = parse(gzip.open(f, 'rt').read(), ymd)
    print(len(R))
    for b in R[0]: print(b)
