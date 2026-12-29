# 南部支所観測所 2011年3月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2011/03.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：4ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 713 | 31 | `source_blank`: 31 |
| `precipitation_mm` | 744 | 713 | 31 | `source_blank`: 31 |
| `wind_speed_m_s` | 744 | 713 | 31 | `source_blank`: 31 |
| `wind_direction` | 744 | 713 | 31 | `source_blank`: 31 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 29 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 31 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 31 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計；未知分類を除く） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `5b8919c0e42e0ee3f31b6c17349ae757742df89436e456c132f5b8f305943e83` | verified |
| `precipitation` | `precipitation.xls` | `626dea2b540e69a8bd802659d8cda30b2b46bb667479906315f4381ce2f642fb` | verified |
| `wind_speed` | `wind_speed.xls` | `b0d913b7a57bb5db4c5b598f0a956499d26c001ec7367b0a1d3bebdc22583e59` | verified |
| `wind_direction` | `wind_direction.xls` | `f793041e2681378cd5d656af6c28d37fcce7cec2d61a14964e4042dbad789fae` | verified |

## 特記事項

- 旧気温帳票の日の重複列ACと最低気温AD・時刻AEを見出しにより識別。重複日は主日付に一致するか空欄であることを検証。
- temperature_cの時刻別欄にsource_blankが31セルある。nullとして記録した。
- 降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。
- precipitation_mmの時刻別欄にsource_blankが31セルある。nullとして記録した。
- wind_speed_m_sの時刻別欄にsource_blankが31セルある。nullとして記録した。
- 旧帳票の原セル疑義を承認済みの版別記録として保全した。
- 風向頻度の原見出し「-」をSOURCE_DASHとして保存し、静穏とは同一視しない。
- wind_directionの時刻別欄にsource_blankが31セルある。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
