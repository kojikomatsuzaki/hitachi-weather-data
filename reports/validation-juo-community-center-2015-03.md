# 十王交流センター観測所 2015年3月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2015/03.yaml`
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
| `temperature` | `temperature.xls` | `add05bd7e73b212a2bdc014c2d257d980beb7450ab49f3dacea09e33e02240b5` | verified |
| `humidity` | `humidity.xls` | `1dca411bf0ce87456cd35115ff8437d10e526bdc0b2600194b0b91a902d7a7a0` | verified |
| `precipitation` | `precipitation.xls` | `811b68873fdd0230230780efdb4dcf8a199d27c8180b052589fe2542b35911af` | verified |
| `wind_speed` | `wind_speed.xls` | `80f5fce99df044ba2c0c4b025eb5dae24907bd147fac75b9cdfdaf11fbaa0c09` | verified |
| `wind_direction` | `wind_direction.xls` | `cd9c6a5ec05d60465dcf51d627eab8c79e050494d25baf18efef137104eff6c9` | verified |

## 特記事項

- 気温の月最低極値の行の次行に追加の発生日・時刻の記録があるため、additional_occurrencesとして保持した。
- temperature_cの時刻別欄にsource_dashが1セルある（7日8時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが1セルある（7日8時）。nullとして記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（7日8時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが1セルある（7日8時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
