# 十王交流センター観測所 2023年4月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2023/04.yaml`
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
| `wind_direction` | 720 | 711 | 9 | `source_missing`: 9 |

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
| `temperature` | `temperature.xls` | `c817d0db8a2b9c7adcc700a20b1425927ac398b0541556935b09b3606d62532c` | verified |
| `humidity` | `humidity.xls` | `f0eedde5acab2ea507140fe38badc79be4452adacd393e954b242ef69a30c6f7` | verified |
| `precipitation` | `precipitation.xls` | `6fd082b5ced585bdab59d1b34e4742db354ad5e881eaf70f74cc569f61b7863c` | verified |
| `wind_speed` | `wind_speed.xls` | `e4b4544df883759945121cd9a2b2e759e3be51a7080a327d0c5a901c63d6a8c5` | verified |
| `wind_direction` | `wind_direction.xls` | `c3de4794f049839410b5a55e0cc7690ee2aae346743af0860d0630af208c5608` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（27日21時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（14日, 25日, 27日, 28日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが9セルある（1日6時, 10日19時, 14日6時, 16日9時, 26日7時, 27日21時, 28日2時, 28日22時, 30日17時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
