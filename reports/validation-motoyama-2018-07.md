# 本山観測所 2018年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2018/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_dash`: 2 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_dash`: 2 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 742 | 2 | `source_dash`: 2 |
| `wind_direction` | 744 | 742 | 2 | `source_blank`: 2 |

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
| `temperature` | `temperature.xls` | `e373227155c7b0b01038113cbae50ce0357b491c6b41a450c27a7abdfdcbca84` | verified |
| `humidity` | `humidity.xls` | `6a70a245a47967e9e8946b1c36e7c1c577f7c4d0b0d5029db277352fdf188ea6` | verified |
| `precipitation` | `precipitation.xls` | `9a55b67c50d3d822ba7c7994c45a6752681f463db520e75092ea6f7d32174cd8` | verified |
| `wind_speed` | `wind_speed.xls` | `8a8d99b79b1ae7f9f04f63a3f79687e64ad33f52f134af00c3b8bee5adb1d5cc` | verified |
| `wind_direction` | `wind_direction.xls` | `1c10f11e1956bbdf297acc71b98ea88551aa2753923c3608360f91aab25db1ff` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが2セルある（24日10時, 24日11時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが2セルある（24日10時, 24日11時）。nullとして記録した。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（24日10時, 24日11時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（12日, 21日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_blankが2セルある（24日10時, 24日11時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
