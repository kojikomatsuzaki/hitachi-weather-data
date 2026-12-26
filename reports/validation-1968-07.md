# 1968年7月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1968/07.yaml`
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
| `precipitation_mm` | 744 | 145 | 599 | `source_blank`: 599 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 124 | 0 | — |
| `sunshine_duration_h` | 527 | 171 | 356 | `source_blank`: 356 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 723 | 21 | `source_dash`: 21 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1968.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `6774cbe46681ff4e02dfe70ed42ce77b8f963cb320297750ccc53aa65b236471` | verified |
| humidity | `humidity.zip` | `humi1968.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `9d93f306a97615fb3d13675fee0bfdf36c76e4a5798d2bc45dd7a5491d404fd7` | verified |
| precipitation | `precipitation.zip` | `prec1968.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `ba6d5aa51f1d8a82e5196504325fa5f96baba535d14a3bf57dd0e40f256d72e0` | verified |
| pressure | `pressure.zip` | `pres1968.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `43b51a3ae3b64ca4efb96f38e31fad8c138028f2d2cd5c17a7bccdf623b64ab8` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1968.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `dc5899add0c0c1f3c2a79a12853092970e54d84eb6e3c16047aee01a11f77213` | verified |
| wind_speed | `wind_speed.zip` | `wv1968.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `12803c8acfe9dc32d256a4e470cc06d657751800baa4ab4081b4d4ba4953acc6` | verified |
| wind_direction | `wind_direction.zip` | `wd1968.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `996ae28ec48418c0d00742fae4655e0a80294a425bfbdc8f30d2f1fe7a21487d` | verified |
| weather_code | `weather_code.zip` | `weat1968.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `32dcf8df908d78752b7a7bb639a7182e8c4a6cbe927af7e16e49a4610336bc80` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1968.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1968.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」（全角）で、集計表の題字「天気の出現頻度（9時）」（半角）とも時刻は一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1968年は全月値がある。
- 海面気圧の7月6日21時欄は999.5hPa、同時刻の現地気圧は988.2hPaと記録されており、両者の差は他のセルの約5〜8hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
