# 1961年1月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1961/01.yaml`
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
| `precipitation_mm` | 744 | 63 | 681 | `source_blank`: 680, `unrecognized_source_value`: 1 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 124 | 0 | — |
| `sunshine_duration_h` | 527 | 239 | 288 | `source_blank`: 288 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 710 | 34 | `source_dash`: 34 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1961.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `b4aeee8a2f749a087315f659fac7cd4c285cc31e8344646c8cd772c77fd9aa95` | verified |
| humidity | `humidity.zip` | `humi1961.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `ae88ba4cff009eb9e6457e78af3da07dee727e5118353fe594a5f3b0d6981119` | verified |
| precipitation | `precipitation.zip` | `prec1961.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `e9296bbeebb9e3cf9c2df61c14c01eee7f197dc26fc1a3416dc316501b3f500d` | verified |
| pressure | `pressure.zip` | `pres1961.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `043a912f7e3c01d5d206d11ef8ec1b48e2913612e05861544a6b37013f3d926e` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1961.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `c53c308b57484c427b6ef1ceac3dba954571e83486cdeef20cc67e621ec37c3a` | verified |
| wind_speed | `wind_speed.zip` | `wv1961.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `40e56a31abfbb5d4f7d7bab32424c89636b738835a009e95c293b86cffa355b8` | verified |
| wind_direction | `wind_direction.zip` | `wd1961.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `a05a84aea9023d8c90cf84d62a1925467a09b79b325bfa36a4ee2d6ff4499bde` | verified |
| weather_code | `weather_code.zip` | `weat1961.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `f61c23fc0347f4c221dd972d7764428e83b6ac23a341576ff6b23ef4b8dbbf92` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1961.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1961.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1961年は全月値がある。
- 降水量の1月10日20時欄の文字列注記「.」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。解釈せずセルの位置どおりに記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
