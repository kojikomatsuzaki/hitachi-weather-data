# 北部消防署観測所 2023年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2023/04.yaml`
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
| `wind_speed_m_s` | 720 | 719 | 1 | `source_blank`: 1 |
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
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `9dbbcc9e1f7f783ec7fc018d56912773a29b475947e4f5a638e5bcb58fdf36eb` | verified |
| `humidity` | `humidity.xls` | `4c207bfdd5285740511e34c7bf90148f5b7a978305e640a3dfdb2435f45c1c50` | verified |
| `precipitation` | `precipitation.xls` | `299739e78040f02836cdbe0f98c932a13c02f55a7881e23962e6b7d9cd9ef0f1` | verified |
| `wind_speed` | `wind_speed.xls` | `eeebd392fe82efc8da2792cfd685f84324d02043361c561770cf696ad4fa45fb` | verified |
| `wind_direction` | `wind_direction.xls` | `9ac0c810fc937eed06c1934adb8c43d56eebb062d2ea8e03a4270b0c52f8a13c` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（4日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（18日23時, 27日21時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
