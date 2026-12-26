# 1965年11月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1965/11.yaml`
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
| `precipitation_mm` | 720 | 115 | 605 | `source_blank`: 605 |
| `station_pressure_hpa` | 120 | 120 | 0 | — |
| `sea_level_pressure_hpa` | 120 | 120 | 0 | — |
| `sunshine_duration_h` | 510 | 198 | 312 | `source_blank`: 312 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 688 | 32 | `source_dash`: 32 |
| `weather_code` | 30 | 30 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1965.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `bb1942e2e0c337e00a0cbacc6cf408250f01d12d6444ac5df8141cd17a40921f` | verified |
| humidity | `humidity.zip` | `humi1965.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `68d44c0f95fd7ed6e02b31cf6e486375cf06b3424db30eaf253cc5d0152053f6` | verified |
| precipitation | `precipitation.zip` | `prec1965.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `2cc649ab28412da6ff082819cbcd636dbd89e0f3a5c5cbf90a6c4ffffb5fcb44` | verified |
| pressure | `pressure.zip` | `pres1965.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `c74030dc1fb0802214d98344f43f02cae82f07148384e2814f486acf4d56e2a5` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1965.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `a4a5fb4ad37c4ce14a4ddd92ae339558ba3b22ff6871d02077204a31ace7247d` | verified |
| wind_speed | `wind_speed.zip` | `wv1965.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `f819d134e98de6fe8ddd0f5ac4566de82741d3cac00fa3e6d54197330f09bde1` | verified |
| wind_direction | `wind_direction.zip` | `wd1965.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `11df120586b8f93115901fe80754809a55f9c9e332c1d6b2d10e06f4f1403f18` | verified |
| weather_code | `weather_code.zip` | `weat1965.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `fb116cc48bf73d04f2465fe12273b599d3d0ee969da06b8398f9f62aceb61ef6` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1965.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1965.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1965年は全月値がある。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
