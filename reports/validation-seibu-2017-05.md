# 西部支所観測所 2017年5月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2017/05.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_dash`: 2 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_dash`: 2 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 742 | 2 | `source_dash`: 2 |
| `wind_direction` | 744 | 742 | 2 | `source_blank`: 2 |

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
| `temperature` | `temperature.xls` | `5c2398a5277a41792e77fe7068f552b2d58f9b78d2394759b17874d864dea493` | verified |
| `humidity` | `humidity.xls` | `dd36a83279466703725327896947e6d9443c2bf43d0d497107b6adb8894f50e8` | verified |
| `precipitation` | `precipitation.xls` | `ffcb40e61b3a4c9f726c0d801564405003b6296b2fe715eb466af9fac40fed5b` | verified |
| `wind_speed` | `wind_speed.xls` | `a77e0b3caeaedbb77a9d7f339e6814fa2f150b3ed4dae82b6e7d60ea2bf6e220` | verified |
| `wind_direction` | `wind_direction.xls` | `7cef5105feea4657ea1161bebd4c3d357739a8afa88de7c9916c26eba2d3fa1f` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが2セルある（12日14時, 12日15時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが2セルある（12日14時, 12日15時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（7日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（12日14時, 12日15時）。nullとして記録した。
- wind_directionの時刻別欄にsource_blankが2セルある（12日14時, 12日15時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
