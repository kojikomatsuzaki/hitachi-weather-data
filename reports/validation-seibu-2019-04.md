# 西部支所観測所 2019年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2019/04.yaml`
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
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `d487fe6ecde37a4dcf42fd2a6467c6df10ac0435021a55c7e7a0ab3263ba0af5` | verified |
| `humidity` | `humidity.xls` | `c08462b513ab3b35eb7e6e595f329bb444f8dcb36d87ae00e31cde19351dab45` | verified |
| `precipitation` | `precipitation.xls` | `73bcceb524e0c435caf8ae1f82fd3e4c997afa168a9149422831968c23532f53` | verified |
| `wind_speed` | `wind_speed.xls` | `46e0f0a21f579d1f29793f8c9c3ce85750e2a2f2585ae87fd4d7fe7660570418` | verified |
| `wind_direction` | `wind_direction.xls` | `dca36cec624a778b5838a08f468b3964ceb6971d61ac7702e5fabdbef28b0606` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（17日9時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（17日9時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが1セルある（17日9時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 21日, 24日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（17日9時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
