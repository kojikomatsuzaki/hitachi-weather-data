# 北部消防署観測所 2020年2月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2020/02.yaml`
- 日数：29
- 時間観測レコード数：696
- 日別集計数：29
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 696 | 694 | 2 | `source_blank`: 2 |
| `relative_humidity_percent` | 696 | 694 | 2 | `source_blank`: 2 |
| `precipitation_mm` | 696 | 696 | 0 | — |
| `wind_speed_m_s` | 696 | 693 | 3 | `source_blank`: 3 |
| `wind_direction` | 696 | 692 | 4 | `source_missing`: 4 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 29 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 29 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 29 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 29 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 29 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `cbee8945f546e7d9100b4c75ef2b839db98f1c4456273026f902874fd498675c` | verified |
| `humidity` | `humidity.xls` | `4eb177b582501fe16ecb72af52fc77046a767e7e3d55d852333ad8c9465e14d0` | verified |
| `precipitation` | `precipitation.xls` | `ff860cd078c6cd541e40710cea7ba3c10802070313698495bfb24da5a4c2189d` | verified |
| `wind_speed` | `wind_speed.xls` | `06dca1e441d41db9772447ea4d50d83ba2b24e2a9f9c1f7d6094ac1dc06f223b` | verified |
| `wind_direction` | `wind_direction.xls` | `42ff619591950de0e0853703fbe545ff3775c2267963f75829f289201ed4e2b0` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（11日6時, 11日10時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（11日6時, 11日10時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（5日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_blankが3セルある（11日5時, 11日6時, 11日10時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（3日, 15日, 24日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが4セルある（7日10時, 11日5時, 11日6時, 11日10時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
