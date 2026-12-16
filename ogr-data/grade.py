# 開催の種類（SG・G1級・女子戦・ルーキー・一般）を公式成績（K）の開催名から決める（12/16夜、タクゾーさん「人気の開催はズレが締切で消える」）
import re, glob
from pathlib import Path
D = r'[０-９0-9]+'
SG = re.compile(rf'^第{D}回(ボートレース(クラシック|オールスター|メモリアル|ダービー)|グランプリ|グランドチャンピオン|オーシャンカップ|チャレンジカップ|ＳＧ)')
G1 = re.compile(r'開設.*周年記念|地区選手権|ダイヤモンドカップ|ＢＢＣトーナメント|ヤングダービー|レディースチャンピオン|マスターズチャンピオン|クイーンズクライマックス|高松宮記念|レディースオールスター|全日本王者決定戦|競艇王チャレンジカップ|京極賞|赤城雷神杯|太閤賞|鳳凰賞|海の王者決定戦|全日本覇者決定戦|中国地区|四国地区|九州地区|近畿地区|関東地区|東海地区')
W = re.compile(r'レディース|ヴィーナス|クイーン|女子|プリンセス')
def kind(title):
    t = title.strip()
    if SG.search(t): return 'SG'
    if G1.search(t) and not re.search(r'ウィンボ|ボートピア|オラレ|ＢＴＳ|エディウィン|ミニボ|チケットショップ|ペラボ|外向', t): return 'G1級'
    if W.search(t) and '男女' not in t: return '女子戦'
    if 'ルーキー' in t: return 'ルーキー'
    return '一般'
def table(kdir=Path(__file__).resolve().parent / 'official/K'):
    out = {}
    for f in sorted(Path(kdir).glob('K*.txt')):
        d = '20' + f.stem[1:]; j = None; L = f.read_text(encoding='utf-8').splitlines()
        for i, l in enumerate(L):
            m = re.match(r'^(\d\d)KBGN', l)
            if m: j = m.group(1)
            if '＊＊＊　競走成績　＊＊＊' in l and j: out[(d, j)] = (kind(L[i + 2]), L[i + 2].strip())
    return out
if __name__ == '__main__':
    import collections
    T = table(); print(collections.Counter(k for k, t in T.values()))
    for k in ('SG', 'G1級', '女子戦'): print(k, sorted({t for kk, t in T.values() if kk == k})[:12])
