# 南部支所観測所 2024年8月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2024/08.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `unrecognized_source_value`: 1 |
| `relative_humidity_percent` | 744 | 743 | 1 | `unrecognized_source_value`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_blank`: 1 |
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
| 風速の日平均（時刻値の平均） | 31 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `0d057d9070c71f0a2b9dc415ba092fe6f7ddd8af829526e8177f5f509083cf5a` | verified |
| `humidity` | `humidity.xls` | `1b414cd0b2851bdef66e3a64fea836ee1f067202832944aa22dcc6a9f8f6d410` | verified |
| `precipitation` | `precipitation.xls` | `01f979529a274d975af4992058e3b79779d39ed417e84408350017b3d3d5eddd` | verified |
| `wind_speed` | `wind_speed.xls` | `e2109a91768951acd21ea127905fdab6d7192a6c31beca15e40c2395419cee5c` | verified |
| `wind_direction` | `wind_direction.xls` | `ce0b2250cda69bd68e3a04a5feb4ef08d36192cacdef1698d7b9458b42918aff` | verified |

## 特記事項

- temperature_cの時刻別欄にunrecognized_source_valueが1セルある（21日12時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にunrecognized_source_valueが1セルある（21日12時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが1セルある（21日12時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（4日, 15日, 23日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（15日4時, 21日12時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
