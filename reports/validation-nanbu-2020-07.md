# 南部支所観測所 2020年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2020/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 739 | 5 | `source_blank`: 5 |
| `relative_humidity_percent` | 744 | 739 | 5 | `source_blank`: 5 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 739 | 5 | `source_blank`: 5 |
| `wind_direction` | 744 | 736 | 8 | `source_missing`: 8 |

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
| `temperature` | `temperature.xls` | `01ed25add777521f6d9634547413c56681386257559923aa32b2fbe54f66570e` | verified |
| `humidity` | `humidity.xls` | `01a74a6c4a1d182100e65518f1adc31b808e81b6c0f8f6e12cfc4aed0ec6e3fa` | verified |
| `precipitation` | `precipitation.xls` | `a52136e9c1a2ea4a58daeb38918d992bce2a99f45443c967ef0dbb8f7a3bbd03` | verified |
| `wind_speed` | `wind_speed.xls` | `288c71b869fe98ae67466de5fe7b0f174bfceea4b5377ef8d026b5199b1cad6e` | verified |
| `wind_direction` | `wind_direction.xls` | `8e3f8412fc1dcd7b2c3ab3f7ed43b25366f9cafc4b076e2bad27b6f5d3ca24fa` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが5セルある（2日13時, 5日17時, 20日10時, 23日5時, 31日9時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが5セルある（2日13時, 5日17時, 20日10時, 23日5時, 31日9時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが5セルある（2日13時, 5日17時, 20日10時, 23日5時, 31日9時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（8日, 21日, 22日, 25日, 31日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが8セルある（2日13時, 5日17時, 6日2時, 18日24時, 20日10時, 23日5時, 28日10時, 31日9時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
