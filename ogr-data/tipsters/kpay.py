# 公式「競走成績」（Kファイル）の払戻金の表から、レースごとの当たり目と払戻（100円あたり）を読む
# 表の行：「 1R  1-2-5    1170    1-2-5     430    1-2     320    1-2     190」＝ 3連単・3連複・2連単・2連複
import re
from pathlib import Path
def load(path):
    out = {}; jcd = None
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', line)
        if m: jcd = m.group(1); continue
        m = re.match(r'^\s+(\d{1,2})R\s+([1-6]-[1-6]-[1-6])\s+(\d+)\s+([1-6]-[1-6]-[1-6])\s+(\d+)\s+([1-6]-[1-6])\s+(\d+)\s+([1-6]-[1-6])\s+(\d+)', line)
        if m and jcd:
            r = int(m.group(1)); g = m.groups()
            out[(jcd, r)] = {'3連単': (g[1], int(g[2])), '3連複': ('='.join(sorted(g[3].split('-'))), int(g[4])),
                             '2連単': (g[5], int(g[6])), '2連複': ('='.join(sorted(g[7].split('-'))), int(g[8]))}
    return out
if __name__ == '__main__':
    import sys
    p = load(sys.argv[1]); print(len(p), list(p.items())[:2])
