# 諏訪スポーツ広場観測所 2015年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2015/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `source_dash`: 1 |
| `relative_humidity_percent` | 744 | 738 | 6 | `source_dash`: 6 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_dash`: 1 |
| `wind_direction` | 744 | 743 | 1 | `source_dash`: 1 |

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
| `temperature` | `temperature.xls` | `80edefad01321f2eb381546d58bd4740b149b3e23b7ed2aa7a41641637f29190` | verified |
| `humidity` | `humidity.xls` | `b212d4b81c1df89f1f209d23959f2299500ef6931f910c516f06c65b0b14d476` | verified |
| `precipitation` | `precipitation.xls` | `51d44ebff534dc5ee3173d7d9336f88eb8ea0556e877a770793fc3dbddf3fce5` | verified |
| `wind_speed` | `wind_speed.xls` | `ccaab5a6f3eef6d131edf0daf28310b0878c13b71c4681e5ed8325e16f84f0d3` | verified |
| `wind_direction` | `wind_direction.xls` | `ef66af67aa3ffb07c991627e9194e09942a33124fca29f58a9ae7be8fd9b5d65` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが1セルある（1日9時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが6セルある（1日9時, 3日20時, 3日21時, 4日8時, 4日9時, 5日8時）。nullとして記録した。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（1日9時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが1セルある（1日9時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
