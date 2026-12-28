# 西部支所観測所 2020年9月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2020/09.yaml`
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
| `temperature` | `temperature.xls` | `291e3de364c72ecbaddc3340eaa9698a3d572a03e2b81c46cb080d58a84f641d` | verified |
| `humidity` | `humidity.xls` | `6218209bca597882f1429e5cfc2f87e065a9e94618f853124fc4b840d6f0ac1e` | verified |
| `precipitation` | `precipitation.xls` | `d18b88a0a04cc8bddcc64551c778874b36f01428247457e20f987e06e0e7343a` | verified |
| `wind_speed` | `wind_speed.xls` | `598518cf941d547e78fc2888c58de088ec257304c65f1bd779609899af52d347` | verified |
| `wind_direction` | `wind_direction.xls` | `4df715a97c29bca3a52acd78f19d71495d29c8c9b8b425324b8ae9ffe5da597e` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（3日19時, 16日2時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（3日19時, 16日2時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（4日, 5日, 7日, 14日, 18日, 27日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（3日19時, 16日2時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
