# 西部支所観測所 2024年3月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2024/03.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_blank`: 1, `unrecognized_source_value`: 1 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_blank`: 1, `unrecognized_source_value`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `unrecognized_source_value`: 1 |
| `wind_direction` | 744 | 743 | 1 | `source_blank`: 1 |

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
| `temperature` | `temperature.xls` | `e2199031256321da6218919c36ffd8282e90e3866f77285f6e528c9c96f423a7` | verified |
| `humidity` | `humidity.xls` | `2bb3e0679988cf05f647a03b1059a25416bce1de0c96b3b2e96ea0134de2aef1` | verified |
| `precipitation` | `precipitation.xls` | `1f20075d5197aba12f9d9b9918049430615e1800726ae92d1c259b446988ad66` | verified |
| `wind_speed` | `wind_speed.xls` | `0660c6cf09e3754f60a5c0ca43140175de757a7768a95f637700d7fcf876690f` | verified |
| `wind_direction` | `wind_direction.xls` | `583489562d6184cf06ee100b9a052371683ac17427fe38ad39962ff31a2e3b3e` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（28日19時）。nullとして記録した。
- temperature_cの時刻別欄にunrecognized_source_valueが1セルある（26日10時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（28日19時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にunrecognized_source_valueが1セルある（26日10時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にunrecognized_source_valueが1セルある（26日10時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（7日, 24日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_blankが1セルある（26日10時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
