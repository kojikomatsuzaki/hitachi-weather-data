# 諏訪スポーツ広場観測所 2019年2月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2019/02.yaml`
- 日数：28
- 時間観測レコード数：672
- 日別集計数：28
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 672 | 672 | 0 | — |
| `relative_humidity_percent` | 672 | 672 | 0 | — |
| `precipitation_mm` | 672 | 672 | 0 | — |
| `wind_speed_m_s` | 672 | 664 | 8 | `source_blank`: 8 |
| `wind_direction` | 672 | 664 | 8 | `source_missing`: 8 |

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
| `temperature` | `temperature.xls` | `364c1138c760de3ea5422db45e064ae3ba13285f2d5209967cb84046d85e96e8` | verified |
| `humidity` | `humidity.xls` | `ce65fc8ac9c6e6f1f9fdbd5de75c8597bcf04671eaf283150eb97346bf5d86e5` | verified |
| `precipitation` | `precipitation.xls` | `0f0ed0b17ecf77ba788195435f3a96bd0ddae1169ea9c56c1c0f8cf4485f4d6e` | verified |
| `wind_speed` | `wind_speed.xls` | `c71407207d99f58fe8738f8d87578ab9d2dc91932619eccbaf1eae93c9657fef` | verified |
| `wind_direction` | `wind_direction.xls` | `bbf5bc3c8b07db24a8b714d31b23f93d63b62b41a2bfdf9e4c2ee226e7887d04` | verified |

## 特記事項

- 気温の月最低極値の行の次行に追加の発生日・時刻の記録があるため、additional_occurrencesとして保持した。
- 降水量の最大1時間値が日合計を上回る日がある（1日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_blankが8セルある（1日1時, 1日2時, 1日3時, 1日4時, 1日5時, 1日6時, 1日7時, 1日8時）。nullとして記録した。
- wind_directionの時刻別欄にsource_missingが8セルある（1日1時, 1日2時, 1日3時, 1日4時, 1日5時, 1日6時, 1日7時, 1日8時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
