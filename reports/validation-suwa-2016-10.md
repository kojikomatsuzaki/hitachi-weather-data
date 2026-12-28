# 諏訪スポーツ広場観測所 2016年10月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2016/10.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `source_dash`: 1 |
| `relative_humidity_percent` | 744 | 743 | 1 | `source_dash`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_dash`: 1 |
| `wind_direction` | 744 | 743 | 1 | `source_dash`: 1 |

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
| `temperature` | `temperature.xls` | `50263a94aaf78a7dad9268341856a5d20292ecf81b0b4af4bbd776a438376e15` | verified |
| `humidity` | `humidity.xls` | `77e89de5ab3ac575c28267511d9a6a2f3bf0c54c28c41e4f818cd3a5b77189f3` | verified |
| `precipitation` | `precipitation.xls` | `53162a7998bb559dbcfb112e2ad1b3455d1615a424a91d06f0a62ad11aacdcc7` | verified |
| `wind_speed` | `wind_speed.xls` | `747edd270e50ba2c088433c40febf328450592dad608a9f02f4eaf2700c41f6e` | verified |
| `wind_direction` | `wind_direction.xls` | `67b4b23241acebc252f0215ef64872e2d59e039f41e77249f26c6970cc070206` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが1セルある（12日14時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが1セルある（12日14時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（27日, 29日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（12日14時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが1セルある（12日14時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
