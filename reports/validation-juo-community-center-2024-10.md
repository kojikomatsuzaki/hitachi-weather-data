# 十王交流センター観測所 2024年10月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2024/10.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `source_blank`: 1 |
| `relative_humidity_percent` | 744 | 743 | 1 | `source_blank`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_blank`: 1 |
| `wind_direction` | 744 | 736 | 8 | `source_missing`: 8 |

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
| `temperature` | `temperature.xls` | `2996f5f0946a8fa7b8e172f8dab743eb5fcbcc474fac30e96ffc4dcfa3afbf49` | verified |
| `humidity` | `humidity.xls` | `79fc0733936be9c0e16e1919cf7cf20333fa9edcab5c488a0295607cb30c63c7` | verified |
| `precipitation` | `precipitation.xls` | `ee4026eeb38941574fa109aee52c849daa605c6ce2b5e5264ed6be50eb548fa4` | verified |
| `wind_speed` | `wind_speed.xls` | `a8250be8404a95f722b5c71cb28be7fd3499003fcea4dab4f192f5b3b3f33b3b` | verified |
| `wind_direction` | `wind_direction.xls` | `be496f23c066f220cc5614d7a1ff2edeac86bfee560777a2205e4050a4112834` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（16日21時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（16日21時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが1セルある（16日21時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 4日, 7日, 14日, 19日, 21日, 23日, 26日, 28日, 30日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが8セルある（6日23時, 16日1時, 16日17時, 16日21時, 16日22時, 22日24時, 23日6時, 23日7時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
