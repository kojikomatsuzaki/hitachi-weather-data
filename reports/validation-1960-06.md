# 1960年6月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1960/06.yaml`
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
| `precipitation_mm` | 720 | 106 | 614 | `source_blank`: 614 |
| `station_pressure_hpa` | 120 | 120 | 0 | — |
| `sea_level_pressure_hpa` | 120 | 120 | 0 | — |
| `sunshine_duration_h` | 510 | 195 | 315 | `source_blank`: 315 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 480 | 240 | `source_dash`: 240 |
| `weather_code` | 30 | 30 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1960.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `5fcd364bb64c50ee04d604a32ffcdf0ec471ab35f032813857878922156dc913` | verified |
| humidity | `humidity.zip` | `humi1960.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `3cf2a94d02917e4ba6537590a71e8104255c92d1166ffc2a078179a3a6927e16` | verified |
| precipitation | `precipitation.zip` | `prec1960.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `c9a5eadd15835fa7fcf892ffb01086381bfd4cb4ddebb0008bbc22b3b7ddf084` | verified |
| pressure | `pressure.zip` | `pres1960.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `d51a0fb27ed1404d1cc44a31ccd2b202fe421c73c4cf7f24eb39c2ae6be5966d` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1960.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `78312903d4003b3fc97d5443ea037059bd88f457c8d91efdd045d6d376e3e121` | verified |
| wind_speed | `wind_speed.zip` | `wv1960.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `c8de076f46054e0ee363e615f66e52401e79afed876e0a1a3b2e9044aa1eb84e` | verified |
| wind_direction | `wind_direction.zip` | `wd1960.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `03cbb31d1027a8ee0054246c2a0e4015c3e46c5377988ba18743720fdc96ac6c` | verified |
| weather_code | `weather_code.zip` | `weat1960.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `e2d1e988bdbbffbecb0ec01bbcf1019ed5af5e8d6bbf51e941220ab880a207eb` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1960.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1960.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959・1960年は全月値がある。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
