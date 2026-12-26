# 1963年2月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1963/02.yaml`
- 日数：28
- 時刻レコード数：672
- 日別集計数：28
- YAML再読込：生成直前のデータ構造と一致
- 各月の観測時刻見出し：要素別に照合

## 抽出セル数

| 要素 | セル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 112 | 112 | 0 | — |
| `relative_humidity_percent` | 112 | 112 | 0 | — |
| `precipitation_mm` | 672 | 50 | 622 | `source_blank`: 621, `unrecognized_source_value`: 1 |
| `station_pressure_hpa` | 112 | 112 | 0 | — |
| `sea_level_pressure_hpa` | 112 | 112 | 0 | — |
| `sunshine_duration_h` | 476 | 247 | 229 | `source_blank`: 228, `unrecognized_source_value`: 1 |
| `wind_speed_m_s` | 672 | 672 | 0 | — |
| `wind_direction` | 672 | 647 | 25 | `source_dash`: 25 |
| `weather_code` | 28 | 28 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1963.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `b0f9f637fe7bf9f842b296c16932fb1c356239f5dc3732dc4d3a94ce0471ef27` | verified |
| humidity | `humidity.zip` | `humi1963.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `f52718be6e44c22a6aa8cd7911794bd18dcaa7db9f92e4b49fd36e4755c313f5` | verified |
| precipitation | `precipitation.zip` | `prec1963.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `71a0649f24808bfaf8990fadc21d8077dc78a5e8541a263513dad48ca4e976ab` | verified |
| pressure | `pressure.zip` | `pres1963.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `fae1df524958fde3beb21d13e85da5f45418c2a616a098b6bb859fdc4b6f47ca` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1963.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `57c3579cae93c1a052098e11b5669ce925895044840db75f5efeb07bad63e5aa` | verified |
| wind_speed | `wind_speed.zip` | `wv1963.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `aff86b8410c613860c4ba2b11acecbf58ce8daf215ef023b8cbad10ce7307585` | verified |
| wind_direction | `wind_direction.zip` | `wd1963.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `32707aa03959379f65faabde1dac5c8af412edb912d91f5376671a2022b4f90f` | verified |
| weather_code | `weather_code.zip` | `weat1963.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `0d27bb52eae8b30e1cbe3ff3e07d830726b65829335c39ad4269125f0782955d` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1963.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1963.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1963年は全月値がある。
- 降水量の2月4日5時欄の文字列注記「※2月3日は雪のため、1時間降水量は不正確」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。解釈せずセルの位置どおりに記録した。
- 日照時間の2月11日15時欄の文字列注記「.」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。解釈せずセルの位置どおりに記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
