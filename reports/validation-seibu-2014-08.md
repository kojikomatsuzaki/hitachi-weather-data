# 西部支所観測所 2014年8月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2014/08.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 104 | 640 | `source_blank`: 640 |
| `relative_humidity_percent` | 744 | 104 | 640 | `source_dash`: 640 |
| `precipitation_mm` | 744 | 707 | 37 | `source_blank`: 37 |
| `wind_speed_m_s` | 744 | 104 | 640 | `source_blank`: 640 |
| `wind_direction` | 744 | 104 | 640 | `source_blank`: 640 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 5 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 5 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 5 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `623ec42276da48a8d92c7cf93ca80827e8df6a0557b567ba470817307bae41cd` | verified |
| `humidity` | `humidity.xls` | `df776640aa3135df6e3d67fe71ca9f5a6c59df773da3b2218a8c3adcf137d5a4` | verified |
| `precipitation` | `precipitation.xls` | `8c103a25e32600194d562265083080419b3d07da32d9f00eadf94eb1174bc066` | verified |
| `wind_speed` | `wind_speed.xls` | `037826ef1dc62fe5ff52468ca29b68a6f4fbc2c53b4411bc4ebaf03cdeabe192` | verified |
| `wind_direction` | `wind_direction.xls` | `781a370568a44046bbe4ea556baddfb49838ffb854f99eded36a75737e9cab8b` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが640セルある。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが640セルある。nullとして記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが37セルある。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが640セルある。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 2日, 3日, 4日, 5日, 6日, 7日, 8日, 9日, 10日, 11日, 12日, 13日, 14日, 15日, 16日, 17日, 18日, 19日, 20日, 21日, 22日, 23日, 24日, 25日, 26日, 27日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_blankが640セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
