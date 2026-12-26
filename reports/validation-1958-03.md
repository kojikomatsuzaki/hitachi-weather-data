# 1958年3月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1958/03.yaml`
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
| `precipitation_mm` | 744 | 87 | 657 | `source_blank`: 655, `unrecognized_source_value`: 2 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 0 | 124 | `source_blank`: 124 |
| `sunshine_duration_h` | 527 | 219 | 308 | `source_blank`: 308 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 733 | 11 | `source_dash`: 11 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1958.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `666c2be099e8ce5178e7f7478a5be8b7073528b823681acf2701893cd7d28f83` | verified |
| humidity | `humidity.zip` | `humi1958.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `c26b9a771fd22c197a8deb434c1c7d7aa83db577b3af76dfdc5c8438c1bcb996` | verified |
| precipitation | `precipitation.zip` | `prec1958.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `12d8135d32c53f16eae4e63f479207037f9ec6ffa4c54312c46c7a85895818fd` | verified |
| pressure | `pressure.zip` | `pres1958.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `6c50cc82cefb9ebcb9eea3add7f128d6d75b2bc03b0b07cfddb08f847c035b3a` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1958.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `423d06f7a34c5ac3a1ded728951308dee12608c87099dd0aef7cc2dbf37f892e` | verified |
| wind_speed | `wind_speed.zip` | `wv1958.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `8d815e7878c9f864c556a250a4632307c728479785d6147cd80558727fbfabd4` | verified |
| wind_direction | `wind_direction.zip` | `wd1958.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `988f04c06cad0890ffba000de5372cb1852838793ae21f802bea56ffb31374d2` | verified |
| weather_code | `weather_code.zip` | `weat1958.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `3fdc4c381e2c78773284f67eab16e46108fc5a9d9c9744754cfc570338b4c9e0` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1958.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1958.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻で空欄である。
- 降水量の3月6日11時欄の文字列注記「時間降水量：不明」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。
- 降水量の3月7日12時欄の文字列注記「同」は数値化せず、`null`と`unrecognized_source_value`、`raw_values`の原文字列で保存した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
