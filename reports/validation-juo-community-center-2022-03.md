# 十王交流センター観測所 2022年3月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2022/03.yaml`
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
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 736 | 8 | `source_blank`: 1, `source_missing`: 7 |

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
| `temperature` | `temperature.xls` | `d1483770de366aa9842f1bfab1ed83bdc8b2154607fa1e5baae8dfc540b43baf` | verified |
| `humidity` | `humidity.xls` | `a4665e064238f75eb313a68466f75c4b8133f2378965c0113820bfc64f38fd22` | verified |
| `precipitation` | `precipitation.xls` | `4c932aae43cb5f7df313cf7cf8cebffbb66d2d0b5125ee06dc5920466edf0630` | verified |
| `wind_speed` | `wind_speed.xls` | `0a1649974325a2e2b08db9c5bb426ed4815215e3a9d88a1f36f1666cbdd73775` | verified |
| `wind_direction` | `wind_direction.xls` | `06dc18fc86348bbeec3703cf53aac64baa129c688169ffd105923b2286deb286` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（8日17時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（8日17時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（28日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（13日, 31日）。最多風向は原資料の欄どおり記録した。
- 風向の月間出現回数の最多が同数である（NW, NNWが各92回）。最多風向は原資料の表記どおり記録した。
- wind_directionの時刻別欄にsource_blankが1セルある（8日17時）。nullとして記録した。
- wind_directionの時刻別欄にsource_missingが7セルある（2日2時, 2日6時, 9日1時, 11日6時, 12日5時, 13日24時, 27日3時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
