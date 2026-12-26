# 1964年4月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1964/04.yaml`
- 日数：30
- 時刻レコード数：720
- 日別集計数：30
- YAML再読込：生成直前のデータ構造と一致
- 各月の観測時刻見出し：要素別に照合

## 抽出セル数

| 要素 | セル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 120 | 120 | 0 | — |
| `relative_humidity_percent` | 120 | 120 | 0 | — |
| `precipitation_mm` | 720 | 176 | 544 | `source_blank`: 544 |
| `station_pressure_hpa` | 120 | 120 | 0 | — |
| `sea_level_pressure_hpa` | 120 | 120 | 0 | — |
| `sunshine_duration_h` | 510 | 164 | 346 | `source_blank`: 345, `unrecognized_source_value`: 1 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 696 | 24 | `source_dash`: 24 |
| `weather_code` | 30 | 30 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1964.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `4a3d675fdc1697cedd833fc2a38830630550ed36c0e482d779d117c71de7279a` | verified |
| humidity | `humidity.zip` | `humi1964.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `9f758d21d0947ab52f3365437d6ab2a4cbf04ff55c47a9c14db90730ff0a5380` | verified |
| precipitation | `precipitation.zip` | `prec1964.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `bbc9f7da8aeba1c17607531c23db264d8e6a960d3690c2d6a6f51a418646c0f6` | verified |
| pressure | `pressure.zip` | `pres1964.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `fb614cd0fec1e3d8706d419cc09ceb8768219c0b37a1619c6cab9d90a8224890` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1964.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `729e4708cedf74658ccf525c838546f9034fbb4936cd671c104f1703a46e7e87` | verified |
| wind_speed | `wind_speed.zip` | `wv1964.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `221903ea8b33c9382a291f068f75a65187729578d3645b4c19e9023ebef067fa` | verified |
| wind_direction | `wind_direction.zip` | `wd1964.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `b2c896e8cfdec09cd0e2f92a46ae4340bf7f8d04bffb5596c214e46c0013bdf3` | verified |
| weather_code | `weather_code.zip` | `weat1964.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `84b71689317c1c85eca90cd12401bed1f2e6a992120f3aa67ad8a5da703f76d6` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1964.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1964.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1964年は全月値がある。
- 日照時間の4月27日16時欄の文字列注記「.」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。解釈せずセルの位置どおりに記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
