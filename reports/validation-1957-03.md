# 1957年3月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1957/03.yaml`
- 日数：31
- 時刻レコード数：744
- 日別集計数：31
- YAML再読込：生成直前のデータ構造と一致
- 各月の観測時刻見出し：要素別に照合

## 抽出セル数

| 要素 | セル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 124 | 124 | 0 | — |
| `relative_humidity_percent` | 124 | 124 | 0 | — |
| `precipitation_mm` | 744 | 51 | 693 | `source_blank`: 693 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 0 | 124 | `source_blank`: 124 |
| `sunshine_duration_h` | 527 | 285 | 242 | `source_blank`: 242 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 733 | 11 | `source_dash`: 11 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1957.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `44d56de3a363faec51a2761f33ad2c8e63ec17611701cdcfffaf57381a0ae9f1` | verified |
| humidity | `humidity.zip` | `humi1957.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `f40530f85cad101440590c19acfb17dcab0f9a18109bc24c5884699254e273cd` | verified |
| precipitation | `precipitation.zip` | `prec1957.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `c5674cdaa160f2779253d894cf694afa332cb1e93827bbf06a3072156babe33e` | verified |
| pressure | `pressure.zip` | `pres1957.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `c044b0f7bc70bf3e987ae8f14337c083ed489021dce28c72a497196cb8b28dc8` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1957.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `ad1346f80fd36ee0643189d3d31aef48667e7c31e1a45a7ccdc352b4938a12f4` | verified |
| wind_speed | `wind_speed.zip` | `wv1957.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `03da7826c2ef983c14fcf235404daa9b094b5984d1363d04c9ac5ea93686b81e` | verified |
| wind_direction | `wind_direction.zip` | `wd1957.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `03b5d71ccf8503514e01e535803e522a8843fc92bfc8d13696447bfd53f803d3` | verified |
| weather_code | `weather_code.zip` | `weat1957.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `8dcf769b16795ab315fadfcf7a7b35a4705572838c48216a3a7b2b6499afd056` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1957.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1957.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
