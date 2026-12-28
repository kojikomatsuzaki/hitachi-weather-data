# 南部支所観測所 2021年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2021/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_blank`: 2 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_blank`: 2 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 742 | 2 | `source_blank`: 2 |
| `wind_direction` | 744 | 741 | 3 | `source_missing`: 3 |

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
| `temperature` | `temperature.xls` | `8e4487c868d7830a93b076e259ac5e8adac5d8b2034471cd2ebbc36c17c9671f` | verified |
| `humidity` | `humidity.xls` | `6a2d01de383f8dc73ec3b32f9a71250a0ac328bdd47a45c69193ab0ab3f1710e` | verified |
| `precipitation` | `precipitation.xls` | `3200987dac9e19ad314860c3e014cc74174b0a7e93fd2d18481759f6f02bae35` | verified |
| `wind_speed` | `wind_speed.xls` | `358493e16d7fc8b15e78841104ac84eec3fc23d32bbd2b9e0da0cbffaf533778` | verified |
| `wind_direction` | `wind_direction.xls` | `0802edf9671234c9b5e73b57569d5232cbcd3c5eafed24f57808f4aea42727a9` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（26日6時, 31日11時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（26日6時, 31日11時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（7日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_blankが2セルある（26日6時, 31日11時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 6日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが3セルある（24日1時, 26日6時, 31日11時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
