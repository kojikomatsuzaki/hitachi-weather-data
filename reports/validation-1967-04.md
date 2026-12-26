# 1967年4月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1967/04.yaml`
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
| `sunshine_duration_h` | 510 | 188 | 322 | `source_blank`: 322 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 697 | 23 | `source_dash`: 23 |
| `weather_code` | 30 | 30 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1967.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `bcb7310258c2394f3e9afb095ccf92590a6135dda0babcbfade664dcbfaba41e` | verified |
| humidity | `humidity.zip` | `humi1967.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `d0839d1e5ee83f0f316e43503d08c2f901a6d58df0df8eda1f7ae51c6d314bbc` | verified |
| precipitation | `precipitation.zip` | `prec1967.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `d8bca0d461e134edb7b3ab43b2c2b2988d06561fb759c45d6d12a860fb763a19` | verified |
| pressure | `pressure.zip` | `pres1967.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `a71b4702215a5e86f3d13aa284fbfe166d80aae2925fab4cd88d8e8216a2a871` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1967.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `f4e1c5ef0ebbfc66cb16ccc2a087874c56f7abb104d61e9a661d6ae40db58fea` | verified |
| wind_speed | `wind_speed.zip` | `wv1967.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `ca95042d76cfd27df0bb6af8eeeb0a6ab3629a2c16027f8e8966ccec401c770c` | verified |
| wind_direction | `wind_direction.zip` | `wd1967.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `25d93d655cceaffedfbd74c43e7a389d40eb16e6bd26b6fcadd9143bde937fc7` | verified |
| weather_code | `weather_code.zip` | `weat1967.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `378ef91d3fc06ee1b84eb49f60638ea1c208d354670c2245882b0302bea2cd35` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1967.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1967.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（9時）」で、集計表の題字「天気の出現頻度（9時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1967年は全月値がある。
- 海面気圧の4月3日15時欄は1007.4hPa、同時刻の現地気圧は1007.4hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の4月3日21時欄は1010.5hPa、同時刻の現地気圧は1010.5hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の4月4日3時欄は1009.1hPa、同時刻の現地気圧は1009.1hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の4月4日9時欄は1002.1hPa、同時刻の現地気圧は1002.1hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
