# 南部支所観測所 2023年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2023/04.yaml`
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
| `wind_direction` | 720 | 719 | 1 | `source_missing`: 1 |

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
| `temperature` | `temperature.xls` | `11443cd04e7d08624827423714ec95a284fa6a73552b4d49e48f64dc330204c7` | verified |
| `humidity` | `humidity.xls` | `a65ca355d681e392c57ae7ecd0c232c1a9f5e6985fb1243c9fee8d23494fe1a0` | verified |
| `precipitation` | `precipitation.xls` | `11eb44fde6b8240c01a5031fcf76fd807b362c110f11cfe8272581405f8f2cf2` | verified |
| `wind_speed` | `wind_speed.xls` | `f25795b36b6a88bfe03cc9a863d0ce65d65fc03612007546f65cb95d632ecf8d` | verified |
| `wind_direction` | `wind_direction.xls` | `87669e4541febf6cbf1b7ad3149558f7bb7fd58eec71bab0c94306c07323721a` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（19日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（27日, 30日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（23日20時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
