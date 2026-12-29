# 南部支所観測所 2005年12月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2005/12.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：4ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 744 | 0 | — |
| `precipitation_mm` | 744 | 120 | 624 | `source_blank`: 624 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 741 | 3 | `source_blank`: 1, `unrecognized_source_value`: 2 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 31 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 5 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 31 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計；未知分類を除く） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `bac457ebe22e92924cc1b64bf36cbb07ada3fd0302d6a4ed53831dca5fc96620` | verified |
| `precipitation` | `precipitation.xls` | `813fdd7f6fe908543f4bf00087a9f055ac56951d9f4631c595ae3ca6ed67e109` | verified |
| `wind_speed` | `wind_speed.xls` | `0e9788f6fc17cd1a40d9cdb56daebbec04af07345cbb0bdb706847c53240ee6e` | verified |
| `wind_direction` | `wind_direction.xls` | `49b7838de2ba08b85f1af13e87840cacdff01f67a1ef8a1e1af2dc195a2e19b3` | verified |

## 特記事項

- 旧気温帳票の日の重複列ACと最低気温AD・時刻AEを見出しにより識別。重複日は主日付に一致するか空欄であることを検証。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが624セルある。nullとして記録した。
- 旧帳票の原セル疑義を承認済みの版別記録として保全した。
- 風向頻度の原見出し「-」をSOURCE_DASHとして保存し、静穏とは同一視しない。
- wind_directionの時刻別欄にsource_blankが1セルある（13日17時）。nullとして記録した。
- wind_directionの時刻別欄にunrecognized_source_valueが2セルある（1日19時, 12日18時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
