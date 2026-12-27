# 十王交流センター観測所 2012年 年次検証報告

- 採録：さやか（2026-12-27）。独立静的検収・証跡監査・オーナー受入待ち。
- 原資料：[https://tenki.city.hitachi.lg.jp/storage/uploads/files/20220329_00000076.xls](https://tenki.city.hitachi.lg.jp/storage/uploads/files/20220329_00000076.xls)
- SHA-256：`d00df1df5ccce5d4c20c496594335e7c10f9342152247fc60a78661ab0841436`（実取得と一致）
- 月別正本12件・年次正本1件、派生JSON13件。時刻別8,784件、日別366日分。
- 原セル照合：23,959件、不一致0件。YAML再読込・派生JSON整合確認済み。
- 提供対象外は欠測と区別し、原表記・集計値を保持する。
- 7月16日：A19=16、AD19=15。双方のセル値、品質フラグ、検知日時、理由、出典版を `source_structure_findings` に記録。観測値は改変しない。
- 時刻別は全セル数値。
- 極値発生日検査では新規疑義の検出なし（比較条件を満たさない月・項目は検出対象外）。
- 月別集計再計算の詳細は各月の検証報告を参照。原資料の表記・不一致は修正しない。

再現手順：原Excelを `build/2012/precipitation.xls` に配置してSHA-256を照合し、
`python scripts/import_other_station_year.py --station juo-community-center --year 2012 --source-directory build/2012`、
`python scripts/verify_other_station_year.py --station juo-community-center --year 2012 --source-directory build/2012`、
`python scripts/generate_web_data.py --station juo-community-center --year 2012` を実行する。
