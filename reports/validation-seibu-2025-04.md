# 西部支所観測所 2025年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2025/04.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 719 | 1 | `source_blank`: 1 |
| `relative_humidity_percent` | 720 | 719 | 1 | `source_blank`: 1 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 709 | 11 | `source_missing`: 11 |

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
| `temperature` | `temperature.xls` | `50a5fdf376d206e5073ee8a1ffa58aeb9aebd6e880f77baa0f873e36a4e62830` | verified |
| `humidity` | `humidity.xls` | `72b524b1ffbd5a736781288df1ef5e0ebf6f8e5b83d187f9c0a21e5f92f358de` | verified |
| `precipitation` | `precipitation.xls` | `4cc4fb6467c3589885d7611d5f594740b9a6e16de9a6739999467f7ac30851a3` | verified |
| `wind_speed` | `wind_speed.xls` | `f4b5d5169b9295feb77438176f63a7a41c38a09390628c06cb88160c4aafa392` | verified |
| `wind_direction` | `wind_direction.xls` | `147a2bb3dee933ccfe9dddccc4036552c8ccb63752a45b4ffd2ee844cf4bea29` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（20日10時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（20日10時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（3日, 14日, 24日, 25日, 26日, 27日, 30日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが11セルある（6日21時, 7日1時, 12日5時, 20日7時, 20日10時, 20日18時, 24日5時, 24日22時, 24日23時, 25日2時, 29日4時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
