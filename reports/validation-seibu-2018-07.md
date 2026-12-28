# 西部支所観測所 2018年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2018/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 741 | 3 | `source_dash`: 3 |
| `relative_humidity_percent` | 744 | 741 | 3 | `source_dash`: 3 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 741 | 3 | `source_dash`: 3 |
| `wind_direction` | 744 | 741 | 3 | `source_dash`: 3 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 31 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 31 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 31 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 31 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `654acc746a2ce7613a3756c111bd9f65d4de925df8c4cffb6d3b291b239f9a57` | verified |
| `humidity` | `humidity.xls` | `37e30e0f3f786953ff177e1da6307073f6dce166c00651b54f30ae0a5cca5c87` | verified |
| `precipitation` | `precipitation.xls` | `aec522bd2bd517a82009251b2ac5d7d9f88fd69b09fd0fb171e453d53af38917` | verified |
| `wind_speed` | `wind_speed.xls` | `cb472076df154543d5291fc7b8e03d6bf63a60ebcbc24142b6917b5b45a6a70f` | verified |
| `wind_direction` | `wind_direction.xls` | `948c41d3d70a5ffad934a45f06b59ac655295e55bad5f8dcd4f387db07cd04a1` | verified |

## 特記事項

- 気温の月最低極値の行の次行に追加の発生日・時刻の記録があるため、additional_occurrencesとして保持した。
- temperature_cの時刻別欄にsource_dashが3セルある（23日11時, 23日12時, 23日13時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが3セルある（23日11時, 23日12時, 23日13時）。nullとして記録した。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- wind_speed_m_sの時刻別欄にsource_dashが3セルある（23日11時, 23日12時, 23日13時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（9日, 24日, 25日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_dashが3セルある（23日11時, 23日12時, 23日13時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
