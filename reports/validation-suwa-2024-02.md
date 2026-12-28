# 諏訪スポーツ広場観測所 2024年2月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2024/02.yaml`
- 日数：29
- 時間観測レコード数：696
- 日別集計数：29
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 696 | 694 | 2 | `source_blank`: 1, `unrecognized_source_value`: 1 |
| `relative_humidity_percent` | 696 | 694 | 2 | `source_blank`: 1, `unrecognized_source_value`: 1 |
| `precipitation_mm` | 696 | 696 | 0 | — |
| `wind_speed_m_s` | 696 | 696 | 0 | — |
| `wind_direction` | 696 | 695 | 1 | `source_missing`: 1 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 29 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 29 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 29 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 28 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 29 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `01a38877823ae38c65710a284a0cce133cfbf11d70d928e11ea0a12c8d566a8c` | verified |
| `humidity` | `humidity.xls` | `cc7c6017693ff6d396085132c638498031ef346d2b3e3fe0e191a918226ab954` | verified |
| `precipitation` | `precipitation.xls` | `127a7b68a0293f6c2a6c596311f1089cfdbb0bc0b646feb79b35e70e3330f1be` | verified |
| `wind_speed` | `wind_speed.xls` | `1f0152fc6f82e49b39f27a640ee051b468b710c4630bda739640d86b36be2721` | verified |
| `wind_direction` | `wind_direction.xls` | `c6c6eb4cb7c3d466a8d0551004eee8949ae613c4ac3d1bf951a9e6fbd53f661b` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（16日12時）。nullとして記録した。
- temperature_cの時刻別欄にunrecognized_source_valueが1セルある（17日13時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（16日12時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にunrecognized_source_valueが1セルある（17日13時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（5日, 17日, 18日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（16日12時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
