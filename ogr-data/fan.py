# 公式「レーサー期別成績」（fanファイル）を読む。バイト数はShift_JISで数える
from pathlib import Path
F = [('toban', 4), ('name', 16), ('kana', 15), ('branch', 4), ('cls', 2), ('era', 1), ('birth', 6), ('sex', 1), ('age', 2),
     ('height', 3), ('weight', 2), ('blood', 2), ('win', 4), ('top2', 4), ('n1', 3), ('n2', 3), ('runs', 3), ('fin', 2), ('vic', 2), ('st', 3)]
for c in range(1, 7): F += [(f'c{c}n', 3), (f'c{c}top2', 4), (f'c{c}st', 3), (f'c{c}strank', 3)]
F += [('cls1', 2), ('cls2', 2), ('cls3', 2), ('ab1', 4), ('ab', 4), ('year', 4), ('term', 1), ('from', 8), ('to', 8), ('ki', 3)]
for c in range(1, 7):
    F += [(f'c{c}r{k}', 3) for k in range(1, 7)]
    F += [(f'c{c}{k}', 2) for k in ('F', 'L0', 'L1', 'K0', 'K1', 'S0', 'S1', 'S2')]
F += [('xL0', 2), ('xL1', 2), ('xK0', 2), ('xK1', 2), ('home', 6)]
DIV = {'win': 100, 'top2': 10, 'st': 100, 'ab1': 100, 'ab': 100}
for c in range(1, 7): DIV.update({f'c{c}top2': 10, f'c{c}st': 100, f'c{c}strank': 100})
TEXT = {'name', 'kana', 'branch', 'cls', 'era', 'blood', 'cls1', 'cls2', 'cls3', 'home', 'from', 'to', 'toban', 'birth'}
def parse_line(line):
    b = line.rstrip('\r\n').encode('cp932', errors='replace')
    out, i = {}, 0
    for k, n in F:
        v = b[i:i + n].decode('cp932', errors='replace').strip().replace('　', ' ').strip(); i += n
        if k in TEXT: out[k] = v
        else:
            try: out[k] = int(v) / DIV.get(k, 1)
            except ValueError: out[k] = None
    out['F'] = sum(out.get(f'c{c}F') or 0 for c in range(1, 7))
    return out
def load(path):
    return [parse_line(l) for l in Path(path).read_text(encoding='utf-8').splitlines() if l.strip() and l[:4].isdigit()]
if __name__ == '__main__':
    import sys
    rs = load(sys.argv[1]); print(len(rs)); r = rs[0]
    print({k: r[k] for k in ['toban', 'name', 'cls', 'win', 'st', 'from', 'to', 'F', 'c1st', 'c4st', 'c1n', 'c1r1', 'home']})
