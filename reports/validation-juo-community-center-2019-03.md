# 十王交流センター観測所 2019年3月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2019/03.yaml`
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
| `temperature` | `temperature.xls` | `401ed42abc5ba8b87cf3023a74ed9687f6ce6254b7537b61542baa7acc681e68` | verified |
| `humidity` | `humidity.xls` | `c49c899bb47526c7f7b7a9809a4345fbf6b938d864a312143403a1ed519200d6` | verified |
| `precipitation` | `precipitation.xls` | `39d47ec61e29573808b6d97da2c6316d5f6af2ab1df48da3f3192f30a31afda9` | verified |
| `wind_speed` | `wind_speed.xls` | `b413cc72c70cc62aeda00371a73ec01553c54d8aa2aab57625b2d2d8c2be2586` | verified |
| `wind_direction` | `wind_direction.xls` | `1f33b42d939c613023e9b19da63b5d5995b8e9f74959ee89066124e3df2c5f6f` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（26日10時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（26日10時）。nullとして記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（26日10時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
