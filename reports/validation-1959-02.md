# 1959年2月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1959/02.yaml`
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
| `precipitation_mm` | 672 | 130 | 542 | `source_blank`: 541, `unrecognized_source_value`: 1 |
| `station_pressure_hpa` | 112 | 112 | 0 | — |
| `sea_level_pressure_hpa` | 112 | 112 | 0 | — |
| `sunshine_duration_h` | 476 | 152 | 324 | `source_blank`: 324 |
| `wind_speed_m_s` | 672 | 672 | 0 | — |
| `wind_direction` | 672 | 632 | 40 | `source_dash`: 40 |
| `weather_code` | 28 | 28 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1959.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `bef3c831234a373230a9aa83085b8e8f9fe633abf65ba50edc6199cd80a1087d` | verified |
| humidity | `humidity.zip` | `humi1959.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `7d1a110986620c86212b0dede54333fed39cee474dd241ebcbe788491a5c0287` | verified |
| precipitation | `precipitation.zip` | `prec1959.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `e9d16ce53e11209e7a792ee901dcc091f5437c750dc71f3bc041ed11ecb65e48` | verified |
| pressure | `pressure.zip` | `pres1959.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `28d5affc4da27fd4be0d856b97b9f3226bdafba6e1f88976e4d17f3c5d94d1c1` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1959.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `b25c6999e92dcec1ad4366d1d86cb37b4cda762ea2f6bd2ed5cc85ed391a04c7` | verified |
| wind_speed | `wind_speed.zip` | `wv1959.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `b3ebc5f86ac2a23bb34822b6337fb802b60210cebf30b8628fa6c5adf6ae5f09` | verified |
| wind_direction | `wind_direction.zip` | `wd1959.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `a2d5bd68f7c7818e89b658b2886d9a93c0a6302a4dd359c263de2c512cc8e07e` | verified |
| weather_code | `weather_code.zip` | `weat1959.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `82b2c4ce276d8eb14bd87d8b88c78ecb3ccc9efddc19434f426126886580533d` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1959.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1959.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959年は全月値がある。
- 降水量の2月25日7時欄の文字列注記「※2月24日は雪のため、1時間降水量は観測できなかった。」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。注記文が指す日とセルの行は1日ずれているが、解釈せずセルの位置どおりに記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
