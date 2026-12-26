# 1962年10月データ検証報告

## 検証結果

- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）
- YAML：`data/hitachi-city-hall/1962/10.yaml`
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
| `sunshine_duration_h` | 527 | 191 | 336 | `source_blank`: 336 |
| `wind_speed_m_s` | 744 | 744 | 0 | — |
| `wind_direction` | 744 | 731 | 13 | `source_dash`: 13 |
| `weather_code` | 31 | 31 | 0 | — |

## 原資料の同一性

原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。

| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |
|---|---|---|---|---|---|
| temperature | `temperature.zip` | `temp1962.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | `a44e83255827c5863908f5f3abcbb9982a52132116bb494dfc7157bebf2f0734` | verified |
| humidity | `humidity.zip` | `humi1962.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | `5ed2db4e9c3e765029be0646ee2525599308e0a477f73cd5d7328f41c3368d91` | verified |
| precipitation | `precipitation.zip` | `prec1962.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | `235bb4541478bf56e0a73fdb433efb199d6cfd0b80243edf19aab2799f024dc2` | verified |
| pressure | `pressure.zip` | `pres1962.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | `a7c19a2db5b0723493905cb90380ea2882003517d394c46de20c5e9e23d92a96` | verified |
| sunshine_duration | `sunshine_duration.zip` | `sunL1962.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | `be19879b18c4375af282119f77bde524cd73983e3766b6cda8b08f5e040e7003` | verified |
| wind_speed | `wind_speed.zip` | `wv1962.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | `ab9d9898fcfe088ca02d40862d0b85b7def4404c3b38865bafb6ab09e0d89424` | verified |
| wind_direction | `wind_direction.zip` | `wd1962.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | `8db7d4f722a805e83178f57311d7dd08522c2ced2669407160d60e8bee465de8` | verified |
| weather_code | `weather_code.zip` | `weat1962.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | `38d53ea183fcd129a7f5c564b796c48aeceab264cac323b86bcc3bdf4c25b407` | verified |
| global_solar_radiation | `global_solar_radiation.zip` | `sunF1962.xls (not present)` | `f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0` | `not_applicable` | archive_verified_member_absent |
| dew_point_temperature | `dew_point_temperature.zip` | `dewp1962.xls (not present)` | `bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201` | `not_applicable` | archive_verified_member_absent |

## レイアウト上の注意

- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時（1956年と同じ）。
- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。
- 天気シートの題字は「(13)天気（９時）」で、集計表の題字「天気の出現頻度（９時）」とも一致するため9時として記録した。
- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。
- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。
- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1962年は全月値がある。
- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。
