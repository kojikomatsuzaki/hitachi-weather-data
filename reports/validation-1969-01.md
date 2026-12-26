# 1969年1月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1969/01.yaml`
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
| `precipitation_mm` | 744 | 123 | 621 | `source_blank`: 621 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 124 | 0 | — |
| `sunshine_duration_h` | 527 | 209 | 318 | `source_blank`: 318 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 744 | 0 | — |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1969.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `ba5a8af30759c91ecfd73d96641261ade786e2654c4f665fed59f12b3b00f3f7` | verified |
| humidity | `humidity.zip` | `humi1969.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `52fce51ec421fc8c5e30328f8afbcf2b9f688e911f5fe5f554935a672ba52f31` | verified |
| precipitation | `precipitation.zip` | `prec1969.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `abc6c61a060e79f6b318ca79aa5b85ac82472d8e2c78506c4b889c70d69da0ff` | verified |
| pressure | `pressure.zip` | `pres1969.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `e223db69dc67a1759448f303ce72ecfe8001500de8e0f1d3d145952e07783085` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1969.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `2d562848903740d60a4e3ab12957ff3feb05db56aa882f2e232bbe3e401ba3cc` | verified |
| wind_speed | `wind_speed.zip` | `wv1969.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `ba3048c8e579fd0a3a4ea34fab713019d0842a5a88f4253953486398a5ebf259` | verified |
| wind_direction | `wind_direction.zip` | `wd1969.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `6c03a7b0f91a02562d9b04506c4d1bf1bd9ef2806665e03d50a512b9db34e1fa` | verified |
| weather_code | `weather_code.zip` | `weat1969.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `1e66d7099a73efc22759f0b9b6cbd401b26c3feb7d558c8ebcb35aea677eaf74` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1969.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1969.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」（全角）で、集計表の題字「天気の出現頻度（9時）」（半角）とも時刻は一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1969年は全月値がある。
- 海面気圧の1月11日15時欄は1012.5hPa、同時刻の現地気圧は1012.5hPaと記録されており、両者の差は他のセルの約6〜9hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の1月11日21時欄は1011.3hPa、同時刻の現地気圧は1011.3hPaと記録されており、両者の差は他のセルの約6〜9hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の1月12日3時欄は1011.0hPa、同時刻の現地気圧は1011.0hPaと記録されており、両者の差は他のセルの約6〜9hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の1月12日9時欄は1012.5hPa、同時刻の現地気圧は1012.5hPaと記録されており、両者の差は他のセルの約6〜9hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 海面気圧の1月31日15時欄は1009.6hPa、同時刻の現地気圧は1012.3hPaと記録されており、両者の差は他のセルの約6〜9hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
