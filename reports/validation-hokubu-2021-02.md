# 北部消防署観測所 2021年2月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2021/02.yaml`
- 日数：28
- 時間観測レコード数：672
- 日別集計数：28
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 672 | 669 | 3 | `source_blank`: 3 |
| `relative_humidity_percent` | 672 | 669 | 3 | `source_blank`: 3 |
| `precipitation_mm` | 672 | 672 | 0 | — |
| `wind_speed_m_s` | 672 | 670 | 2 | `source_blank`: 2 |
| `wind_direction` | 672 | 668 | 4 | `source_missing`: 4 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 28 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 28 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 28 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 28 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 28 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `ebf82effc50ae43fbfdbbfead4fe320cfbcc288c22126057cdebeaea216951fb` | verified |
| `humidity` | `humidity.xls` | `511a194341fe9b485535d8b8cb4e16e277491962ecbb243d1e08f5231b2335b6` | verified |
| `precipitation` | `precipitation.xls` | `80ee527c0983dcaeb600db4d1be65ea0e6ddabacc2ccc2c17aeca51eac492570` | verified |
| `wind_speed` | `wind_speed.xls` | `f067c1eeb3f2c94e53df3bb923c1373f4879afe98febde0e81c73a57bc6f34f2` | verified |
| `wind_direction` | `wind_direction.xls` | `6af2986461e9f3f9470e79775c5a0d4f15ad413f24bf930f7def3625dbe2a166` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが3セルある（17日10時, 17日11時, 19日24時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが3セルある（17日10時, 17日11時, 19日24時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが2セルある（17日10時, 19日24時）。nullとして記録した。
- wind_directionの時刻別欄にsource_missingが4セルある（17日10時, 17日23時, 19日24時, 21日1時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
