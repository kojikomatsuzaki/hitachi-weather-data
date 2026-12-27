# 北部消防署観測所 2018年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2018/07.yaml`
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
| `temperature` | `temperature.xls` | `6212cd085a93c4354bf4c4760048cb08b23e795c82a938d3dcd01d1170ab300e` | verified |
| `humidity` | `humidity.xls` | `9357abdd8180a2b899c405b0726a231a917ca4578cfd9b886cb032e828312c62` | verified |
| `precipitation` | `precipitation.xls` | `8adc3c834185d445ae065b2bfa383581e5b70e6f557a2d4fad05674ab15135ad` | verified |
| `wind_speed` | `wind_speed.xls` | `d2574bce9cd2c9d6e1567e18492974be489b13f528a7f4c2e3d6a5a32b04c372` | verified |
| `wind_direction` | `wind_direction.xls` | `af4fdb22b0e4acae948158cb4f0187df3c56062caa0efa5cc341d8079ce039cb` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが2セルある（20日16時, 20日17時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが2セルある（20日16時, 20日17時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（20日16時, 20日17時）。nullとして記録した。
- wind_directionの時刻別欄にsource_blankが2セルある（20日16時, 20日17時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
