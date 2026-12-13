# 1953年2月データ検証報告

## 検証結果

- 判定：合格
- 生成ファイル：`data/hitachi-city-hall/1953/02.yaml`
- 日数：28
- 時刻レコード数：504
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ZIPのSHA-256：8ファイルすべて一致

## 観測要素別の抽出件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 112 | 112 | 0 | — |
| `relative_humidity_percent` | 112 | 112 | 0 | — |
| `precipitation_mm` | 672 | 0 | 672 | `source_blank`: 672 |
| `station_pressure_hpa` | 112 | 112 | 0 | — |
| `sea_level_pressure_hpa` | 112 | 0 | 112 | `source_blank`: 112 |
| `sunshine_duration_h` | 476 | 0 | 476 | `source_blank`: 476 |
| `wind_speed_m_s` | 112 | 112 | 0 | — |
| `wind_direction` | 112 | 106 | 6 | `source_dash`: 6 |
| `weather_code` | 28 | 28 | 0 | — |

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
| 1953-02-01 6時 | -1.3 | 72.0 | 1009.9 | 7.4 | NW | — |
| 1953-02-01 9時 | 1.7 | 60.0 | 1009.9 | — | NW | 1 |

## 年代による構造差

- 気温、湿度、現地気圧、風速、風向は6時・9時・14時・22時の記録である。
- 天気は9時の記録であり、2000年以降の12時とは異なる。
- 降水量表は1時から24時の欄を持つが、1953年2月の時刻別セルはすべて空欄で、日合計のみ値がある。
- 露点温度と全天日射量は1953年の公開資料に収録されていない。
- 海面気圧の表は存在するが、1953年2月の時刻別セルはすべて空欄である。
- 風向に全角の「Ｎ」が1件含まれていたため、NFKC正規化で「N」として記録した。
- 風速は9時欄が空欄で10時欄に全日分の値がある。列ずれか観測時刻の違いかは確定できないため、欄の時刻どおり記録した。
- 日照時間の時刻別セルはこの月の全日・全時刻で空欄で、日合計のみ値がある。

## 現段階での保留事項

- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 月別集計値と階級別日数は、別工程で採録する。
