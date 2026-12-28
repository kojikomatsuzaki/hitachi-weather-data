# 西部支所観測所 2021年7月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/seibu/2021/07.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 716 | 28 | `source_blank`: 28 |
| `relative_humidity_percent` | 744 | 716 | 28 | `source_blank`: 28 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 744 | 0 | — |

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
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `1fdb8af79f91ad384958907ea78d1ff48ef919f884ecd5732437343622814451` | verified |
| `humidity` | `humidity.xls` | `7efbb95d12069c012447eedf2fb2d5d6795baf89392e0c31f7d0bacdf0249fcf` | verified |
| `precipitation` | `precipitation.xls` | `d2647393d4b8c96e2bb52994e40af3ef6f0f2f8e980084df822e9134ba396c7f` | verified |
| `wind_speed` | `wind_speed.xls` | `c8466a61760dfe1845a0316cc1a1c6e0250ff6b1dac436975a6b040c773d73b9` | verified |
| `wind_direction` | `wind_direction.xls` | `4a3cc24b782389f299d4acfbdaa571baca99bc26c72770d304be5d8b0b9fc067` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが28セルある。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが28セルある。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（1日, 2日, 4日, 5日, 8日, 9日, 10日, 11日, 12日, 28日, 29日）。最多風向は原資料の欄どおり記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
