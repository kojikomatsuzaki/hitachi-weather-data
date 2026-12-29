# 南部支所観測所 2013年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2013/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：4ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 599 | 145 | `source_blank`: 145 |
| `precipitation_mm` | 744 | 599 | 145 | `unrecognized_source_value`: 145 |
| `wind_speed_m_s` | 744 | 598 | 146 | `unrecognized_source_value`: 146 |
| `wind_direction` | 744 | 599 | 145 | `unrecognized_source_value`: 145 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 24 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 24 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 1 |
| 風速の日平均（時刻値の平均） | 24 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計；未知分類を除く） | 31 | 7 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `2c3cf3afcf4cd07c3e39d7d3510f331b96949e03a910c41df71a7d0832046f31` | verified |
| `precipitation` | `precipitation.xls` | `b2fad79669c3ee7d4ec4a8b84af282bf0cf9b462b010891220e7c950cb38f2ec` | verified |
| `wind_speed` | `wind_speed.xls` | `04b3ea693c3d9729df63c6b5c7a6f20c11e3118f6dd97c2a06823e3aae569890` | verified |
| `wind_direction` | `wind_direction.xls` | `9c52725a3b934025afcf8854dc9176227424ef88e212cbeefc3a3b6a7cf24391` | verified |

## 特記事項

- 観測所名のない原資料を公式掲載区分のリンクにより帰属判定し、原題字と承認来歴を保持した。
- temperature_cの時刻別欄にsource_blankが145セルある。nullとして記録した。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にunrecognized_source_valueが145セルある。nullとして記録した。
- 観測所名のない原資料を公式掲載区分のリンクにより帰属判定し、原題字と承認来歴を保持した。
- wind_speed_m_sの時刻別欄にunrecognized_source_valueが146セルある。nullとして記録した。
- 旧帳票の原セル疑義を承認済みの版別記録として保全した。
- 観測所名のない原資料を公式掲載区分のリンクにより帰属判定し、原題字と承認来歴を保持した。
- 風向頻度の原見出し「-」をSOURCE_DASHとして保存し、静穏とは同一視しない。
- wind_directionの時刻別欄にunrecognized_source_valueが145セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
