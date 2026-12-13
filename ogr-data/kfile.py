# 公式「競走成績」（Kファイル）を読む：レースごとの艇・登録番号・展示・進入・スタートタイミング・着順
import re
from pathlib import Path
ROW = re.compile(r'^\s+(\S{1,3})\s+([1-6])\s+(\d{4})\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d\.\d\d|-+|\s*)\s+([1-6])\s+(F?L?\d?\.\d\d|L|F|-+)')
def load(path):
    races, jcd, cur = [], None, None
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', line)
        if m: jcd = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', line)
        if m and jcd and ('H1' in line or 'Ｈ' in line or 'm' in line):
            cur = {'j': jcd, 'r': int(m.group(1)), 'boats': {}}; races.append(cur); continue
        m = ROW.match(line)
        if m and cur is not None:
            pos, b, toban, _, mot, boat, ex, course, st = m.groups()
            stv = None
            if re.match(r'^F?\d?\.\d\d$', st.replace('L', '')):
                stv = float(st.replace('F', '').replace('L', '')); stv = -stv if st.startswith('F') else stv
            cur['boats'][b] = {'pos': pos, 'toban': toban, 'ex': float(ex) if re.match(r'\d\.\d\d', ex.strip() or 'x') else None,
                               'course': int(course), 'st': stv, 'F': st.startswith('F')}
    return [r for r in races if r['boats']]
if __name__ == '__main__':
    import sys
    rs = load(sys.argv[1]); print(len(rs)); print(rs[0])
