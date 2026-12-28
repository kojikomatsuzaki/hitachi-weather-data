# 西部支所観測所 2014年9月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2014/09.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 720 | 0 | — |
| `relative_humidity_percent` | 720 | 719 | 1 | `source_dash`: 1 |
| `precipitation_mm` | 720 | 321 | 399 | `source_blank`: 399 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 720 | 0 | — |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 30 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 30 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 30 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `623ec42276da48a8d92c7cf93ca80827e8df6a0557b567ba470817307bae41cd` | verified |
| `humidity` | `humidity.xls` | `df776640aa3135df6e3d67fe71ca9f5a6c59df773da3b2218a8c3adcf137d5a4` | verified |
| `precipitation` | `precipitation.xls` | `8c103a25e32600194d562265083080419b3d07da32d9f00eadf94eb1174bc066` | verified |
| `wind_speed` | `wind_speed.xls` | `037826ef1dc62fe5ff52468ca29b68a6f4fbc2c53b4411bc4ebaf03cdeabe192` | verified |
| `wind_direction` | `wind_direction.xls` | `781a370568a44046bbe4ea556baddfb49838ffb854f99eded36a75737e9cab8b` | verified |

## 特記事項

- relative_humidity_percentの時刻別欄にsource_dashが1セルある（14日3時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（11日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが399セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
