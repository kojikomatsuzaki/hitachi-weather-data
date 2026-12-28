# 本山観測所 2023年9月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2023/09.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 650 | 70 | `source_blank`: 70 |
| `relative_humidity_percent` | 720 | 650 | 70 | `source_blank`: 70 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 650 | 70 | `source_blank`: 70 |
| `wind_direction` | 720 | 650 | 70 | `source_missing`: 70 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 28 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 28 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 28 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `c951b9e158378ce76cdb2e31995613a6750afc16c62088b10020f4afcebe68d7` | verified |
| `humidity` | `humidity.xls` | `e367dfbcc22d26a83461deec33c71970cd70abc3442f239d6f314581fc3e1a97` | verified |
| `precipitation` | `precipitation.xls` | `2e8dd693b3af8216cede64514f11974f8f257998d1e9d33422845f6738eb77b1` | verified |
| `wind_speed` | `wind_speed.xls` | `8061f36bd5dc9ab22c5711dfb54ec8e40d3e3d50f327b97b1b8d8e57bf3b4495` | verified |
| `wind_direction` | `wind_direction.xls` | `42178333346db7a238512f9bbeb6bf64ba829ae42511cff9a5a3d0b595959714` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが70セルある。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが70セルある。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（5日, 12日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_blankが70セルある。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 2日, 3日, 5日, 6日, 9日, 10日, 11日, 12日, 13日, 14日, 15日, 16日, 17日, 18日, 19日, 20日, 21日, 22日, 23日, 24日, 26日, 27日, 29日, 30日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが70セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
