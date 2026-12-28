# 本山観測所 2025年12月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2025/12.yaml`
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
| `wind_direction` | 744 | 743 | 1 | `source_missing`: 1 |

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
| `temperature` | `temperature.xls` | `caf6a18af3ad1ed1447b35be221990c08504afcd84808d1e718b5d52fbad24de` | verified |
| `humidity` | `humidity.xls` | `e41dcbacbfe6737a3bd156536ceda80dfd85086f5568f17d7d24a0870108f796` | verified |
| `precipitation` | `precipitation.xls` | `f440c766f70159a004aa5e9bc6fe2e63b2492dd62e4e2d94f220af2a5773da31` | verified |
| `wind_speed` | `wind_speed.xls` | `a018e6664c01d5b12ac1855cd54dd12fac5f1260143a2bc2381455339ab2d1d3` | verified |
| `wind_direction` | `wind_direction.xls` | `0e10ac59a359a0575699d8ebedbe1cb148cb5b76227e6755b22ce7f5f132307b` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（20日20時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（20日20時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（14日, 22日, 24日, 25日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（20日20時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
