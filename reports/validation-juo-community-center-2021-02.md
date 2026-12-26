# 十王交流センター観測所 2021年2月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2021/02.yaml`
- 日数：28
- 時間観測レコード数：672
- 日別集計数：28
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 672 | 671 | 1 | `source_blank`: 1 |
| `relative_humidity_percent` | 672 | 672 | 0 | — |
| `precipitation_mm` | 672 | 672 | 0 | — |
| `wind_speed_m_s` | 672 | 672 | 0 | — |
| `wind_direction` | 672 | 668 | 4 | `source_missing`: 4 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 28 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 28 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 28 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 28 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 28 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `267a2d0c13202342dcd4fb0c7db489652b417c038807d65d6afad4dfdaefbc94` | verified |
| `humidity` | `humidity.xls` | `25e5c11d14547a08e9c2d0c0d5ae238f4942020718b1a1aa590373bb6b3047b7` | verified |
| `precipitation` | `precipitation.xls` | `1c47c3349d5a975f2d6b693ea0f75869eca2fa5395c99706956be4360ba9dadc` | verified |
| `wind_speed` | `wind_speed.xls` | `337e7a49fb6540a24af7c6c6d637aa58343f92d0ab9bd46c3a5a6a35b9b2d7cc` | verified |
| `wind_direction` | `wind_direction.xls` | `b62dd31057ff00413e586b065981ce18eee3e02dabedcdb7cbcd3a6bafe930d4` | verified |

## 特記事項

- 気温の月最低極値の行の次行に追加の発生日・時刻の記録があるため、additional_occurrencesとして保持した。
- temperature_cの時刻別欄にsource_blankが1セルある（17日15時）。nullとして記録した。
- 湿度の時刻値に0.0%の記録がある（17日15時）。欠測かどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（2日, 13日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが4セルある（13日6時, 20日8時, 22日17時, 25日5時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
