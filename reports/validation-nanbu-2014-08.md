# 南部支所観測所 2014年8月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2014/08.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 736 | 8 | `source_dash`: 8 |
| `relative_humidity_percent` | 744 | 104 | 640 | `source_blank`: 640 |
| `precipitation_mm` | 744 | 711 | 33 | `source_blank`: 33 |
| `wind_speed_m_s` | 744 | 440 | 304 | `source_dash`: 304 |
| `wind_direction` | 744 | 440 | 304 | `source_dash`: 304 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 31 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 5 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 19 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `2b8471500f4e0168c30f3f65c9b80eb74f8560e0c7737e75534599f4d113461f` | verified |
| `humidity` | `humidity.xls` | `1543ee7622b779eaf7f6cd5bc3b5fad95f5859c333dc7621d45f3834e57e5214` | verified |
| `precipitation` | `precipitation.xls` | `ab87b148d330a20004881215bbd028ba35ebc095686345d6d80240f98eaa8575` | verified |
| `wind_speed` | `wind_speed.xls` | `6787b7a4a947bdf80b6e0a44739bfeb221548f19ad0c3cab605ed132ee9adbcf` | verified |
| `wind_direction` | `wind_direction.xls` | `3c4b7eb965251d72a5bdbe81da4b6952d7502967a0aac28be8a70598ed6dd999` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが8セルある（19日9時, 19日10時, 19日11時, 19日12時, 19日13時, 19日14時, 19日15時, 19日16時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが640セルある。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（29日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが33セルある。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_dashが304セルある。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが304セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
