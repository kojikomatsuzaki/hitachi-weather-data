# 南部支所観測所 2017年5月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2017/05.yaml`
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
| `wind_direction` | 744 | 743 | 1 | `source_blank`: 1 |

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
| `temperature` | `temperature.xls` | `7c54e48b3bfdea1bd624d35e3585a6e14a8a8b5adb8a9d99ece01ebd479f89c7` | verified |
| `humidity` | `humidity.xls` | `8e3789f3016bfdc4760225d89412f17e64ce0dae0837fb943082ec7c214520c8` | verified |
| `precipitation` | `precipitation.xls` | `695f92235d286f25b6b4eb6d7c655065381f0510a1d37f3dc1ca5f358c263375` | verified |
| `wind_speed` | `wind_speed.xls` | `28358a9717b4c00470069208979dd6131e947b40d5bb721a458ec74edb721ad2` | verified |
| `wind_direction` | `wind_direction.xls` | `70788b2ff13a6e5489276c9d5ecb5b4f3ffe45fe3dc7677525ec7f7af08deae0` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが1セルある（12日17時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが1セルある（12日17時）。nullとして記録した。
- 承認済み原資料題字誤記を source_structure_findings に原セル・原表記・承認来歴とともに保持した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（12日17時）。nullとして記録した。
- wind_directionの時刻別欄にsource_blankが1セルある（12日17時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
