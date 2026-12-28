# 本山観測所 2015年1月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2015/01.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 744 | 0 | — |
| `relative_humidity_percent` | 744 | 743 | 1 | `source_dash`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 742 | 2 | `source_dash`: 2 |
| `wind_direction` | 744 | 742 | 2 | `source_dash`: 2 |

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
| `temperature` | `temperature.xls` | `693bb40814dba18a7505507b01112c7bc0dc80b27e996842a18f6e0189b36654` | verified |
| `humidity` | `humidity.xls` | `5aa8d6d30cd6724cbe80d983e800151ec6ec21b509e75991d6e8bcf934532065` | verified |
| `precipitation` | `precipitation.xls` | `79f4d4fa1512e0edabc72f944ddbe8744a8e0c28baeeeeb64f46947a947574be` | verified |
| `wind_speed` | `wind_speed.xls` | `399c167f0e5e7cd9201c6b3efae402f58e522a65c29b1488f0a4a5dc9905a557` | verified |
| `wind_direction` | `wind_direction.xls` | `3dec527324b0730c44d6e85f1bda7034c9d0f5331d0227bbfc84669c47715bb4` | verified |

## 特記事項

- relative_humidity_percentの時刻別欄にsource_dashが1セルある（27日6時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（28日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（28日7時, 28日8時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが2セルある（28日7時, 28日8時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
