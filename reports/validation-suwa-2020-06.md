# 諏訪スポーツ広場観測所 2020年6月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/suwa/2020/06.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 719 | 1 | `source_blank`: 1 |
| `relative_humidity_percent` | 720 | 719 | 1 | `source_blank`: 1 |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 719 | 1 | `source_missing`: 1 |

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
| 風速の月平均（時刻値の平均） | 1 | 0 |
| 風向の日別出現回数（時刻値からの集計） | 30 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `dbb78eb678c3a2568c9aa5531276d299567a1d69d6caae0c435038aafdf4dceb` | verified |
| `humidity` | `humidity.xls` | `5107d30efd0f2621f011ba7e7d57bf2958b5ad344e301866471d69634891f1c3` | verified |
| `precipitation` | `precipitation.xls` | `c2fa377e6a5eebcaccbcc69c4c398b7cea0cea380914ab2bebc7d01883d260bf` | verified |
| `wind_speed` | `wind_speed.xls` | `436aa07397f8046e557c935be00886d41f66eb305d688c96e1f224d716ff74c9` | verified |
| `wind_direction` | `wind_direction.xls` | `7274172c26900556594ebb099f682cfd4225786a55bc72bdda414b3e2e33f12c` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが1セルある（23日1時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが1セルある（23日1時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（3日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（12日, 27日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが1セルある（23日1時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
