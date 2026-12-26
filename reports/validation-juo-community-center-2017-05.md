# 十王交流センター観測所 2017年5月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2017/05.yaml`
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
| `temperature` | `temperature.xls` | `57db20df8e5e306e386a2893d24deba60e862d59968fd8a7b2f827240885845d` | verified |
| `humidity` | `humidity.xls` | `4f4cf218680a039273ec5001204472f3378dff9403c00638cdac29f31272e3c6` | verified |
| `precipitation` | `precipitation.xls` | `2e930015e4b5991dd64f86f30ac755942db439f6702bb15679aab76524494c7e` | verified |
| `wind_speed` | `wind_speed.xls` | `4bd6712602308d181df8c1e1d50bcdca04e1d9334029dda8117c45a0270e1c30` | verified |
| `wind_direction` | `wind_direction.xls` | `d0a0d482b040e9d386a3fdc5b647519b607afc0effe09c91f82a3063376455b1` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが2セルある（11日10時, 11日11時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが2セルある（11日10時, 11日11時）。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_dashが2セルある（11日10時, 11日11時）。nullとして記録した。
- wind_directionの時刻別欄にsource_blankが2セルある（11日10時, 11日11時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
