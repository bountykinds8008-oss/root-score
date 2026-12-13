import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit
rulekit.compare('exA', '案A：展示番長が展示5・6位なら頭の目を外す')
rulekit.compare('exB', '案B：頭が今日の展示1位のズレ目に+100円')
