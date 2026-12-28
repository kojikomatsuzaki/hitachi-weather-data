# 西部支所観測所 2015年11月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2015/11.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 720 | 0 | — |
| `relative_humidity_percent` | 720 | 714 | 6 | `source_dash`: 6 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 718 | 2 | `source_dash`: 2 |
| `wind_direction` | 720 | 718 | 2 | `source_dash`: 2 |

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
| `temperature` | `temperature.xls` | `eb70af427cd66a09dff928fbf9276941f16a34065e913e1b16571c72d1e98bee` | verified |
| `humidity` | `humidity.xls` | `b7813ef833c2832558c8296c1c35579218c18281ccde9053e4c5b3d6259538b4` | verified |
| `precipitation` | `precipitation.xls` | `a27f9362fbe4becd789fe88556d60eeeca35c1b5b310cacaa43a2234eb55fa37` | verified |
| `wind_speed` | `wind_speed.xls` | `8e0a0d566ccc56ecb3a8982dc3419ee875fc614897333a0ad2c35b4904033de5` | verified |
| `wind_direction` | `wind_direction.xls` | `532ed81cc8514cb82f02c90deba6ba58854d56ddd7ded48a037562c8a7bd648e` | verified |

## 特記事項

- relative_humidity_percentの時刻別欄にsource_dashが6セルある（3日2時, 3日3時, 8日15時, 9日2時, 9日8時, 9日9時）。nullとして記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（24日16時, 24日17時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが2セルある（24日16時, 24日17時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
