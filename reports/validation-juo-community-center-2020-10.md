# 十王交流センター観測所 2020年10月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2020/10.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_blank`: 2 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_blank`: 2 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 719 | 25 | `source_blank`: 25 |
| `wind_direction` | 744 | 742 | 2 | `source_missing`: 2 |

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
| 風速の日平均（時刻値の平均） | 30 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `adbd3c79473a4ba84ef3100347746f86ad3018a8f396e4b05ae1c29b3f7124e3` | verified |
| `humidity` | `humidity.xls` | `bda4da35d625371c629f920f6e9633304728c2cb6e4875cce74ae25411972056` | verified |
| `precipitation` | `precipitation.xls` | `5774c8ced0058a44ef341d63485a8223a55d4e3c02200126fe3559ab4724ae27` | verified |
| `wind_speed` | `wind_speed.xls` | `5b314a5f04cbcb45c7d8b1320f57f283373cff96f6b2169c30e4b229f1c882c0` | verified |
| `wind_direction` | `wind_direction.xls` | `382988ba9e057543a6d127ebed31588c5735c122b032638f2716f497fafec121` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（6日2時, 13日7時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（6日2時, 13日7時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが25セルある。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（4日, 7日, 18日, 24日, 27日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（6日2時, 13日7時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
