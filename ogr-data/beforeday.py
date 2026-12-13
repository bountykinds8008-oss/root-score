# 毎朝：前日までの直近数日で、直前情報（展示タイム・展示ST・風・部品交換）が無い日を、競走成績（K）のレース一覧から集める
import json, datetime as dt, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kfile
from before import parse, OUT
from sim import get, BASE
ROOT = Path(__file__).resolve().parent
today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
for i in range(1, 4):
    d = (today - dt.timedelta(days=i)).strftime('%Y%m%d')
    kf = ROOT / 'official' / 'K' / f'K{d[2:]}.txt'
    if (OUT / f'{d}.json').exists() or not kf.exists(): continue
    races = [(r['j'], r['r']) for r in kfile.load(kf)]
    def one(x):
        try:
            o = parse(get(f"{BASE}/beforeinfo?rno={x[1]}&jcd={x[0]}&hd={d}")); o['j'] = x[0]; o['r'] = x[1]; return o
        except Exception: return None
    with ThreadPoolExecutor(6) as ex: res = [o for o in ex.map(one, races) if o and o['ex']]
    (OUT / f'{d}.json').write_text(json.dumps({'hd': d, 'races': res}, ensure_ascii=False, separators=(',', ':')))
    print('直前情報', d, len(res), '/', len(races), flush=True)
