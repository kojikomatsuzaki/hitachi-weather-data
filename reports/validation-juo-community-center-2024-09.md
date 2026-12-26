# 十王交流センター観測所 2024年9月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/juo-community-center/2024/09.yaml`
- 日数：30
- 時間観測レコード数：720
- 日別集計数：30
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 720 | 720 | 0 | — |
| `relative_humidity_percent` | 720 | 720 | 0 | — |
| `precipitation_mm` | 720 | 720 | 0 | — |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 718 | 2 | `source_missing`: 2 |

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
| `temperature` | `temperature.xls` | `2996f5f0946a8fa7b8e172f8dab743eb5fcbcc474fac30e96ffc4dcfa3afbf49` | verified |
| `humidity` | `humidity.xls` | `79fc0733936be9c0e16e1919cf7cf20333fa9edcab5c488a0295607cb30c63c7` | verified |
| `precipitation` | `precipitation.xls` | `ee4026eeb38941574fa109aee52c849daa605c6ce2b5e5264ed6be50eb548fa4` | verified |
| `wind_speed` | `wind_speed.xls` | `a8250be8404a95f722b5c71cb28be7fd3499003fcea4dab4f192f5b3b3f33b3b` | verified |
| `wind_direction` | `wind_direction.xls` | `be496f23c066f220cc5614d7a1ff2edeac86bfee560777a2205e4050a4112834` | verified |

## 特記事項

- 降水量の最大1時間値が日合計を上回る日がある（1日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（14日24時, 27日3時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
