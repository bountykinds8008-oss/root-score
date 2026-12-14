# 過去データ（2021/12〜2026/7）
- raw/YYYY/YYYYMMDD.json.gz … 締切時の2連単・2連複・3連単・3連複オッズ、結果、出走表（ogr-data/raw と同じ形）
- before/YYYY/YYYYMMDD.json.gz … 直前情報（展示タイム・チルト・部品・スタート展示・風）（ogr-data/before と同じ形）
- 集め方：odds-app ブランチの .github/workflows/ogr-history.yml（ogr-data/history-request.txt を変えると動く）
- アプリの自動実行を重くしないよう、odds-app とは別のブランチに置いている
