# 諏訪スポーツ広場観測所 2021年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2021/04.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 718 | 2 | `source_blank`: 2 |
| `relative_humidity_percent` | 720 | 718 | 2 | `source_blank`: 2 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 718 | 2 | `source_missing`: 2 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 30 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 30 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 30 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `581425dd69b8d9a32f164f80db809536b3dbc3c28cfe1e637152a4481dae044d` | verified |
| `humidity` | `humidity.xls` | `a27d8db0d862eba2a869804d4af7b04c52da69c809fecdd8608bb50ac1d848a2` | verified |
| `precipitation` | `precipitation.xls` | `d78d9cd9053e90b8e051129e2f9efd055c6913c61be356cdfe5e89b56520e502` | verified |
| `wind_speed` | `wind_speed.xls` | `13790abb1df2207a2d520eb4891789f26b4a7d5af374ec3953d40492fbda189f` | verified |
| `wind_direction` | `wind_direction.xls` | `da4a1e0ebbda9fb32a95c018ab396b06471ab6e4b5969e0a55f1ae7ee2d2e1a2` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（23日14時, 23日15時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（23日14時, 23日15時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（30日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（6日, 23日, 24日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（23日14時, 23日15時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
