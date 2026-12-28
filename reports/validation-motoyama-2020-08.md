# 本山観測所 2020年8月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2020/08.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 741 | 3 | `source_blank`: 3 |
| `relative_humidity_percent` | 744 | 741 | 3 | `source_blank`: 3 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 637 | 107 | `source_missing`: 107 |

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
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `1e8e2ad0d87cd3dbe650c25838943562a441bc038e8fad7867a7f1128b84441c` | verified |
| `humidity` | `humidity.xls` | `24eb7388b25a9c90a618f79efabcf01c1c542c7666e6bddb1a082c9695ebef8e` | verified |
| `precipitation` | `precipitation.xls` | `b7532e7f10d12608c14b1f57e45c3745d6a6fcf5cf852f7962e8e72898f50a1c` | verified |
| `wind_speed` | `wind_speed.xls` | `c29e2a8a889776c2c8fe87a1014479a205fe2d7fc2f953e2f6cecf237a3247d0` | verified |
| `wind_direction` | `wind_direction.xls` | `5263effd2427167f22dadb9e73add3c084410090bd1475201babdc0d9b37bf92` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが3セルある（18日4時, 18日17時, 27日18時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが3セルある（18日4時, 18日17時, 27日18時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 2日, 4日, 5日, 6日, 7日, 8日, 9日, 12日, 13日, 15日, 16日, 17日, 18日, 19日, 20日, 21日, 23日, 24日, 25日, 26日, 28日, 29日, 31日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが107セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
