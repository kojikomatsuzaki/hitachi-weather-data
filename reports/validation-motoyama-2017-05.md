# 本山観測所 2017年5月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2017/05.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `source_dash`: 1 |
| `relative_humidity_percent` | 744 | 743 | 1 | `source_dash`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_dash`: 1 |
| `wind_direction` | 744 | 743 | 1 | `source_blank`: 1 |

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
| `temperature` | `temperature.xls` | `b2ba6c084e9207cb3cc2f2ae63291d1b7424b96021111c3ed31abfd0dd806c14` | verified |
| `humidity` | `humidity.xls` | `4e91725c9fcc41413b545f72e85c20b4e9f5af0b34b530213767ea642ee1b0fe` | verified |
| `precipitation` | `precipitation.xls` | `30614cb0f4e5ac51d3bb67cc1c109407bf162acc6fa7fc9fcb4e24c9da650216` | verified |
| `wind_speed` | `wind_speed.xls` | `7c8b17d2a8187a193555d585a9f9879354220c95cdd2a6951e1dc1e00265edf0` | verified |
| `wind_direction` | `wind_direction.xls` | `3abe48dc3aac0afe94896c60f622b24c516094cd7cf573a358d364a9f432f181` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが1セルある（12日10時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが1セルある（12日10時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（12日10時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（16日, 20日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_blankが1セルある（12日10時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
