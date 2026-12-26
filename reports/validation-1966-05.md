# 1966年5月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1966/05.yaml`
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
| `precipitation_mm` | 744 | 160 | 584 | `source_blank`: 584 |
| `station_pressure_hpa` | 124 | 124 | 0 | — |
| `sea_level_pressure_hpa` | 124 | 124 | 0 | — |
| `sunshine_duration_h` | 527 | 238 | 289 | `source_blank`: 289 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 710 | 34 | `source_dash`: 34 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1966.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `21533c6cfd8a00b73f4c5e9c505bb9c704eeace8d1ebeee650c8cdf606f80ebb` | verified |
| humidity | `humidity.zip` | `humi1966.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `5728f24a911a991ae291ef0b288dd4fcd7540585f3152b72e586d3c4fce236bd` | verified |
| precipitation | `precipitation.zip` | `prec1966.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `efaf000046b758e65f8c172a33f25317619809a9cfb88dd2cbe4bfae734f9050` | verified |
| pressure | `pressure.zip` | `pres1966.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `30bf345aca141e5576ab5d360026840dccd449dcd5e7c9ccd61ef5c9bf6cdd43` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1966.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `63ed0c91c200485b65628c95c3407a0f8b6556b31174b82e846f4e3d91ecd8c0` | verified |
| wind_speed | `wind_speed.zip` | `wv1966.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `73c35facf955dead7ea37b2d5617cf43773c0ec78fbf354b4be477fdab380488` | verified |
| wind_direction | `wind_direction.zip` | `wd1966.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `10903cefdfd1474e9796e7388a51323019eaba0800e7abf967c4b4d6815e5575` | verified |
| weather_code | `weather_code.zip` | `weat1966.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `230d0704695e4d96d837690b7c31f46dcee01b05e9ce88c891e242cc2ac0ae5e` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1966.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1966.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1966年は全月値がある。
- 海面気圧の5月30日15時欄は1007.1hPa、同時刻の現地気圧は1007.1hPaと記録されており、両者の差は通常の約5〜7hPaと大きく異なる。原資料の日平均にも算入されている。誤記かどうかは確定できないため、変更せず原資料どおり記録した。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
