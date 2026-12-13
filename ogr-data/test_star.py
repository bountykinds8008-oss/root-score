import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi
def stars(B, th): return [b for b in '123456' if (B[b].get('gw') or 0) >= th]
def mkA(th):
    def f(c):
        s = stars(c['B'], th)
        return 'out' if len(s) == 1 and s[0] == '1' and c['a'] != '1' else None
    return f
def mkB(th):
    def f(c):
        s = stars(c['B'], th)
        return 'out' if len(s) == 1 and s[0] != '1' and c['a'] == s[0] else None
    return f
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
for th in (7.0, 7.5, 8.0):
    rulekit.EXTRA[f'sa{th}'] = mkA(th); rulekit.EXTRA[f'sb{th}'] = mkB(th)
    rulekit.compare(f'sa{th}', f'案A（勝率{th}）：スターが1号艇で、頭がスター以外の目を外す')
    rulekit.compare(f'sb{th}', f'案B（勝率{th}）：スターが2〜6号艇で、頭がスターの目を外す')
