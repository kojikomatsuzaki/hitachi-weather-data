# 北部消防署観測所 2017年11月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2017/11.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 714 | 6 | `source_dash`: 6 |
| `relative_humidity_percent` | 720 | 714 | 6 | `source_dash`: 6 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 720 | 0 | — |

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
| `temperature` | `temperature.xls` | `3c51e75165df341c2741b50c49ff918cc1fbc1a87b2144337aa539e09892181a` | verified |
| `humidity` | `humidity.xls` | `e01628021fe283ea124fa82efebaa98483172530c9f6cceb0ed68fa77ce841a0` | verified |
| `precipitation` | `precipitation.xls` | `74821d5984f74ab9ab49f9e2bcb4fccfa9464dd57766fbe4e6cbfcb8e9e6c347` | verified |
| `wind_speed` | `wind_speed.xls` | `6961318e92826ab186ff7ec142b0ad6738d07e8494f54d5c116c9439ab7d45c3` | verified |
| `wind_direction` | `wind_direction.xls` | `6be919b04b8f328878daa2315f8986712761350907365c092290578a6bb9f741` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが6セルある（5日7時, 5日8時, 5日9時, 5日10時, 5日11時, 5日12時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが6セルある（5日7時, 5日8時, 5日9時, 5日10時, 5日11時, 5日12時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
