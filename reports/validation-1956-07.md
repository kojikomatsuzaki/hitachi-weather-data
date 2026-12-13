# 1956年7月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1956/07.yaml`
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
| `precipitation_mm` | 744 | 0 | 744 | `source_blank`: 744 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 0 | 124 | `source_blank`: 124 |
| `sunshine_duration_h` | 527 | 179 | 348 | `source_blank`: 348 |
| `wind_speed_m_s` | 744 | 31 | 713 | `source_blank`: 713 |
| `wind_direction` | 744 | 27 | 717 | `source_blank`: 713, `source_dash`: 4 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1956.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `de39ffcfc961f3d39aeca61206e1f861c6a7f1d97aa7d01895e17170677567c2` | verified |
| humidity | `humidity.zip` | `humi1956.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `e36c17ad748655eb4b390faa870ffe73e9a918af0cbccc6bf5eb7ff1bde0c6dc` | verified |
| precipitation | `precipitation.zip` | `prec1956.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `4bc0e4775b3a1352512b38aef3c0a4359b6c8e3323d0502b69a7b2c416890dc6` | verified |
| pressure | `pressure.zip` | `pres1956.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `7e1a22f4d04c03eca99e69da79f28bcd3c1702e1a97e78d9bfa454ab2c6b89f9` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1956.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `c876aab7fa53bca32638366292f65648c14e43af7a77b8d0f1b16ed1cff77670` | verified |
| wind_speed | `wind_speed.zip` | `wv1956.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `bc2733650a59052f4d461bde42966a22d63b6185d92f09532411d4fdfedeeb35` | verified |
| wind_direction | `wind_direction.zip` | `wd1956.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `e5c7b1cc84508d89d453ffeea8e9567ff3998c9a96cb9d6d5d8048a2e0bfe835` | verified |
| weather_code | `weather_code.zip` | `weat1956.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `a6dc4649aeb90d557af22096e1767d390dc6ae3289a29c63566593d6a5c3c57d` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1956.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1956.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1955年までは気温・湿度・現地気圧が6, 9, 14, 22時）。
- 風速・風向は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（１２時）」のため12時として記録した。集計表の題字「天気の出現頻度（９時）」との食い違いは未解釈。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 風速・風向はこの月、9時欄のみ値があり他の時刻は全日空欄である。見出しどおり1〜24時で記録し、空欄は`null`と`source_blank`で保存した。
