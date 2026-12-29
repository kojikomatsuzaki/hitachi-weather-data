# 本山観測所 2011年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2011/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：2ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 692 | 52 | `unrecognized_source_value`: 52 |
| `precipitation_mm` | 744 | 692 | 52 | `source_blank`: 1, `source_triple_asterisk`: 51 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 27 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 30 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `64557ced1c718d3969f44fdeca1caf8c7775983b1cd0b79c9c911be3cf107979` | verified |
| `precipitation` | `precipitation.xls` | `03b722742e028adad844b95d0fe31545ee9efdc630e715c2b6aa27785fa7694e` | verified |

## 特記事項

- 旧気温帳票の日の重複列ACと最低気温AD・時刻AEを見出しにより識別。重複日は主日付に一致するか空欄であることを検証。
- temperature_cの時刻別欄にunrecognized_source_valueが52セルある。nullとして記録した。
- 日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが1セルある（30日7時）。nullとして記録した。
- precipitation_mmの時刻別欄にsource_triple_asteriskが51セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
