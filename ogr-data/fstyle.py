# フライングのあとにスタートを「行く選手」「行かなくなる選手」を、公式の期別成績（10年分）から分ける
# Fをした期の前の期（Fなし）と、Fをした期・次の期の平均STを比べる
import json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fan
ROOT = Path(__file__).resolve().parent
def build(until='20260430'):
    hist = defaultdict(list)
    for f in sorted((ROOT / 'official' / 'fan').glob('fan*.txt')):
        for r in fan.load(f):
            if r['to'] and r['to'] <= until and r['st'] and r['runs'] and r['runs'] >= 20:
                hist[r['toban']].append((r['to'], r['st'], r['F'], r['cls']))
    out = {}
    for t, h in hist.items():
        h.sort(); ds = []
        for i in range(1, len(h) - 1):
            if h[i][2] >= 1 and h[i - 1][2] == 0:
                ds.append(round(h[i + 1][1] - h[i - 1][1], 3))   # Fをした期の次の期のST − Fをする前の期のST
        if ds:
            m = sum(ds) / len(ds)
            out[t] = {'n': len(ds), 'd': round(m, 3), 'type': '行かなくなる' if m >= 0.02 else '行く' if m <= 0.0 else 'ふつう', 'base': h[-1][1]}
    return out
if __name__ == '__main__':
    o = build()
    from collections import Counter
    print(len(o), Counter(v['type'] for v in o.values()))
    print('2回以上Fした選手', Counter(v['type'] for v in o.values() if v['n'] >= 2))
    ds = sorted(v['d'] for v in o.values()); print('平均の変化', round(sum(ds) / len(ds), 3), '真ん中', ds[len(ds) // 2])
    (ROOT / 'racers' / 'fstyle.json').write_text(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
