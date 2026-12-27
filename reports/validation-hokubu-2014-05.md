# 北部消防署観測所 2014年5月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2014/05.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 0 | 744 | `source_blank`: 744 |
| `relative_humidity_percent` | 744 | 0 | 744 | `source_blank`: 744 |
| `precipitation_mm` | 744 | 552 | 192 | `source_dash`: 192 |
| `wind_speed_m_s` | 744 | 0 | 744 | `source_blank`: 744 |
| `wind_direction` | 744 | 0 | 744 | `source_blank`: 744 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 0 | 0 |
| 気温の月平均（時刻値の平均） | 0 | 0 |
| 湿度の日平均（時刻値の平均） | 0 | 0 |
| 湿度の月平均（時刻値の平均） | 0 | 0 |
| 降水量の日合計（時刻値の合計） | 23 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 0 | 0 |
| 風速の月平均（時刻値の平均） | 0 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `29a67c363cbfa65b3e245110741de2d516a667b585a46523775ea97bbb954e3f` | verified |
| `humidity` | `humidity.xls` | `9f7cab5a9a2eceea885671b7aadf3fca6710b799b0b45433ee6dc427f6c38a7b` | verified |
| `precipitation` | `precipitation.xls` | `572d2436a1da76075777fd8184d05fe756f663bebb0ea027bf184b7afde11e03` | verified |
| `wind_speed` | `wind_speed.xls` | `6a45f89e0a6bc76fd412b204943c65795afece993f667ba74c3b8dd3ba79dc1a` | verified |
| `wind_direction` | `wind_direction.xls` | `5b84a6ce42a7c869a0dbb6075aea3c7a595288bc2618aa473deef3b9e4c3fad3` | verified |

## 特記事項

- temperature_cの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。
- relative_humidity_percentの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_dashが192セルある。nullとして記録した。
- wind_speed_m_sの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。
- 風向の月間出現回数の最多が同数である（N, NNE, NE, ENE, E, ESE, SE, SSE, S, SSW, SW, WSW, W, WNW, NW, NNW, CALMが各0回）。最多風向は原資料の表記どおり記録した。
- wind_directionの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
