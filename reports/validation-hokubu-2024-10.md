# 北部消防署観測所 2024年10月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2024/10.yaml`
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
| `wind_direction` | 744 | 740 | 4 | `source_missing`: 4 |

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
| `temperature` | `temperature.xls` | `13d6b4326adf97c2deee8f1ce342e4f5b7744616a7c080cb0a91e129f2c9bc1b` | verified |
| `humidity` | `humidity.xls` | `7a43b061e11f1c07cf7fa1200a009fd6b6cc601951db772ebd2be2b463d8ff02` | verified |
| `precipitation` | `precipitation.xls` | `ab9f41ae373d1e64432f24606b3b44f35945c4805f5e7d55c27d8f9574fc5d30` | verified |
| `wind_speed` | `wind_speed.xls` | `af157f1c68cdd31b7c358d0e50f7be454296584ebd474fdec84ce9a72aa45366` | verified |
| `wind_direction` | `wind_direction.xls` | `30997a898dafd9bd1ecf6d107c83cc1f912198ceca859ccfe03016e05e53030f` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（16日21時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（16日21時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（24日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（10日, 12日, 15日, 16日, 19日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが4セルある（4日5時, 7日6時, 15日8時, 16日21時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
