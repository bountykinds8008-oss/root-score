# 書き換えの確認（12/17）：締切前に読んだページ（page）と、夜にもう一度読んだページ（page_late）で、読み取れる買い目が変わった人を出す
import json, sys
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT))
import parse
day = sys.argv[1] if len(sys.argv) > 1 else None
W = defaultdict(lambda: [0, 0, []])
for f in sorted((ROOT / 'posts').glob('*.jsonl')):
    if day and f.stem != day: continue
    for l in f.read_text(encoding='utf-8').splitlines():
        x = json.loads(l)
        if not x.get('page_got') or not x.get('page_late_got'): continue
        a = {(p['jcd'], p['r'], p['type']): set(p['combos']) for p in parse.parse(x)}
        b = {(p['jcd'], p['r'], p['type']): set(p['combos']) for p in parse.parse({**x, 'page': x['page_late'], 'page_got': x['page_got']})}
        w = W[f"{x['src']}/{x['id']}"]; w[0] += 1
        if a != b or parse.RESULT.search(x['page_late'][:300]):
            w[1] += 1; w[2].append(x['link'])
for who, w in sorted(W.items(), key=lambda kv: -kv[1][1]):
    print(who, '記事', w[0], '変わった', w[1], w[2][:3])
