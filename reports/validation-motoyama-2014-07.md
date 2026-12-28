# 本山観測所 2014年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2014/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 0 | 744 | `source_blank`: 240, `source_dash`: 504 |
| `relative_humidity_percent` | 744 | 0 | 744 | `source_blank`: 744 |
| `precipitation_mm` | 744 | 227 | 517 | `source_dash`: 517 |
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
| 降水量の日合計（時刻値の合計） | 10 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 0 | 0 |
| 風速の月平均（時刻値の平均） | 0 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `670b9f76f7e180f493c498ea22384fb95c3c54880a2d4231f185b21b98fb6971` | verified |
| `humidity` | `humidity.xls` | `21ef9e98d1ae2ade4f99d70a0a37f93a3cf20fdba4de0dcefa55d89753f94a2b` | verified |
| `precipitation` | `precipitation.xls` | `fbb2223689564e216c48501fee8694816e72fa4153bc2dafc8a4ab794c63cfc0` | verified |
| `wind_speed` | `wind_speed.xls` | `da4bc988f4a3707bc415e4137c7a699810d22333f6556d98c93bc8264dc137c1` | verified |
| `wind_direction` | `wind_direction.xls` | `ee2c292b478eea51e15795cdb6d12ed41c9ab25d29f10cac5f74cad04d255ba0` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが240セルある。nullとして記録した。
- temperature_cの時刻別欄にsource_dashが504セルある。nullとして記録した。
- relative_humidity_percentの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_dashが517セルある。nullとして記録した。
- wind_speed_m_sの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（23日, 24日, 25日, 26日, 27日, 28日, 29日）。最多風向は原資料の欄どおり記録した。
- 風向の月間出現回数の最多が同数である（N, NNE, NE, ENE, E, ESE, SE, SSE, S, SSW, SW, WSW, W, WNW, NW, NNW, CALMが各0回）。最多風向は原資料の表記どおり記録した。
- wind_directionの時刻別欄は全744セルがsource_blankである。0と断定せずnullとして記録した。この要素の日別・月別集計欄に数値（7や42など）が残っている場合も、原資料の表記どおり保持した。観測値として解釈する際は注意が必要である。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
