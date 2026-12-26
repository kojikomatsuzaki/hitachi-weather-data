# 2026-12-27 作業記録（Muse）

## 十王交流センター観測所2025年分の試行採録

他観測所への展開計画（`metadata/collection-status.yaml`）の試行対象として、
十王交流センター観測所（観測所ID：`juo-community-center`）の2025年分を採録した。

- 公式のその他の観測所一覧（更新日2026-01-23）から、気温・湿度・降水量・
  風速・風向の5ファイルを2026-12-27に取得し、URLとSHA-256を
  `metadata/sources/juo-community-center-2025.yaml`へ記録した。
  原Excelはリポジトリへ複製していない。
- 観測所IDと年を指定できる共通処理を新規作成した。
  出典発見は`scripts/discover_other_station_sources.py`、取込は
  `scripts/import_other_station_year.py`、独立照合は
  `scripts/verify_other_station_year.py`である。
  観測所固有の掲載節・題字は`metadata/stations/juo-community-center.yaml`へ分離した。
- 正本YAMLは`data/juo-community-center/2025/01.yaml`–`12.yaml`で、
  時刻別観測値8,760件、日別集計365日分、月別集計12か月分を区別して保存した。
  気圧・日射量・日照時間・露点温度・天気は提供要素にないため、
  欠測と区別して`not_available_for_period`と記録した。
- 検証は月別報告12件と年次報告
  `reports/validation-juo-community-center-2025.md`にまとめた。
  原Excelとの全セル照合は不一致0件、日別・月別集計の再計算照合も不一致0件だった。
- 表示用JSONは`docs/data/juo-community-center/2025/`へ生成した。
  日立市役所観測所の正本・公開URL・`docs/data/index.json`は変更していない。

特記事項として、2025年2月の降水量は時刻別欄が全て空欄で日合計が
ハイフン表記である一方、月合計欄には0.0と記録されている。
気温の空欄2セル、風向の「欠測」12セル、降水量の最大1時間値が
日合計を上回る日10日、風向の最多風向欄と出現回数の最大が異なる日47日などは、
いずれも原資料どおり記録し、注記を残した。

独立検収が終わるまでは試行採録として扱い、2024年分への遡及や
他観測所への展開は行わない。
