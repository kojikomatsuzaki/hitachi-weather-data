# 1970年9月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1970/09.yaml`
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
| `precipitation_mm` | 720 | 178 | 542 | `source_blank`: 542 |
| `station_pressure_hpa` | 120 | 120 | 0 | — |
| `sea_level_pressure_hpa` | 120 | 120 | 0 | — |
| `sunshine_duration_h` | 510 | 158 | 352 | `source_blank`: 352 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 714 | 6 | `source_dash`: 6 |
| `weather_code` | 30 | 30 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1970.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `7b20a342ced445dce5901cd09d368e8646febc9edc981fee399607293af939ec` | verified |
| humidity | `humidity.zip` | `humi1970.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `0366716f4fab1328badfd363a66c1b086148ed78ea84e3929f54245964da0d28` | verified |
| precipitation | `precipitation.zip` | `prec1970.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `aca36214dc31796f079598094596ee203d779672b777982c67a52b6c903eb499` | verified |
| pressure | `pressure.zip` | `pres1970.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `304295803a732109ab6e6e03bf95edb9191e5c62a798f4d1a1691af47fec10fe` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1970.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `c472bdab806504d122ed37534e5bac5f3c26513509f9a2a71566824e7b87d484` | verified |
| wind_speed | `wind_speed.zip` | `wv1970.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `31768337a081d518124671ada9bd0173105188cbb8b459b4229224e77d47ca53` | verified |
| wind_direction | `wind_direction.zip` | `wd1970.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `f7c06eee916e06775b9e1c45009609d74458162e8f2380761927a7a2dcd2ab61` | verified |
| weather_code | `weather_code.zip` | `weat1970.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `c5ba9d9d829f432c32459848fc8f89c69f6906df731605c91fadb8ef092112ec` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1970.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1970.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」（全角）で、集計表の題字「天気の出現頻度（９時）」（全角）とも時刻は一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1970年は全月値がある。
- 海面気圧の9月17日9時欄は1018.0hPa、同時刻の現地気圧は1018.0hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の9月17日15時欄は1014.4hPa、同時刻の現地気圧は1014.4hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の9月17日21時欄は1013.1hPa、同時刻の現地気圧は1013.1hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の9月18日3時欄は1007.9hPa、同時刻の現地気圧は1007.9hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の9月18日9時欄は1006.0hPa、同時刻の現地気圧は1006.0hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
