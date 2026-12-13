# 1953年6月データ検証報告

## 検証結果

- 判定：合格
- 生成ファイル：`data/hitachi-city-hall/1953/06.yaml`
- 日数：30
- 時刻レコード数：720
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ZIPのSHA-256：8ファイルすべて一致

## 観測要素別の抽出件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 120 | 120 | 0 | — |
| `relative_humidity_percent` | 120 | 120 | 0 | — |
| `precipitation_mm` | 720 | 0 | 720 | `source_blank`: 720 |
| `station_pressure_hpa` | 120 | 30 | 90 | `source_blank`: 90 |
| `sea_level_pressure_hpa` | 120 | 0 | 120 | `source_blank`: 120 |
| `sunshine_duration_h` | 510 | 102 | 408 | `source_blank`: 408 |
| `wind_speed_m_s` | 720 | 720 | 0 | — |
| `wind_direction` | 720 | 551 | 169 | `source_dash`: 169 |
| `weather_code` | 30 | 30 | 0 | — |

## 原ZIPの整合性確認

| 要素 | ZIP | 内部ファイル | SHA-256 | 判定 |
|---|---|---|---|---|
| `temperature` | `temperature.zip` | `temp1953.xls` | `7dc3c5078eb87370eb55911c15bdd8124b8f35927cefa120772a380258087292` | verified |
| `humidity` | `humidity.zip` | `humi1953.xls` | `5e18b17b46d494d920901513c89f5d9cf9f75ba07c24d03607eeb3db6f4a65b4` | verified |
| `precipitation` | `precipitation.zip` | `prec1953.xls` | `716c1ef34a34d0308d5352674b4bac94e20d2d770ffc11b83e971745828ea6d5` | verified |
| `pressure` | `pressure.zip` | `pres1953.xls` | `36b2f96654092b8d794401208fb849d856772debdc9195be87a44aea2ba8632c` | verified |
| `sunshine_duration` | `sunshine_duration.zip` | `sunL1953.xls` | `19b99d40c215cf344c3ff35f3c8ba5cd7695f98c93b6295ce291740a7605ed08` | verified |
| `wind_speed` | `wind_speed.zip` | `wv1953.xls` | `616710658b0cd8ef4887fc5a7e7d94a8f818e3a8675f05a4639a8829a736aa21` | verified |
| `wind_direction` | `wind_direction.zip` | `wd1953.xls` | `44d89d7328636f56afcc7f78ebea68797faedf9ec415b3098b1340a49bdf3e5d` | verified |
| `weather_code` | `weather_code.zip` | `weat1953.xls` | `b3d1d73ad8d066eebea448eeae55ac3ffc9ee1a8b2ae6632eab294a69417846c` | verified |

## 代表値の確認

| 原資料上の日時 | 気温 | 湿度 | 現地気圧 | 風速 | 風向 | 天気 |
|---|---:|---:|---:|---:|---|---|
| 1953-06-01 6時 | 16.5 | 96.0 | — | 4.6 | SSW | — |
| 1953-06-01 9時 | 16.5 | 96.0 | 999.7 | 3.2 | S | 60 |

## 年代による構造差

- 気温、湿度は6時・9時・14時・22時の記録である。
- 現地気圧の時刻見出しはこの月だけ3時・9時・15時・21時である（他月は6時・9時・14時・22時）。誤記か観測時刻変更かは確定できないため、見出しどおり記録した。
- 天気は9時の記録であり、2000年以降の12時とは異なる。
- 降水量表は1時から24時の欄を持つが、1953年6月の時刻別セルはすべて空欄で、日合計のみ値がある。
- 露点温度と全天日射量は1953年の公開資料に収録されていない。
- 海面気圧の表は存在するが、1953年6月の時刻別セルはすべて空欄である。
- 風速と風向はこの月、1時から24時までの毎時記録である。

## 現段階での保留事項

- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 月別集計値と階級別日数は、別工程で採録する。
