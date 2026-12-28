# 本山観測所 2016年1月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/motoyama/2016/01.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 744 | 0 | — |
| `relative_humidity_percent` | 744 | 744 | 0 | — |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 736 | 8 | `source_dash`: 8 |
| `wind_direction` | 744 | 736 | 8 | `source_dash`: 8 |

## 日別・月別集計の再計算照合

原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。不一致がある場合は原資料の値を変更せず、ここに記録する。

| 照合項目 | 照合件数 | 不一致 |
|---|---:|---:|
| 気温の日平均（時刻値の平均） | 31 | 0 |
| 気温の月平均（時刻値の平均） | 1 | 0 |
| 湿度の日平均（時刻値の平均） | 31 | 0 |
| 湿度の月平均（時刻値の平均） | 1 | 0 |
| 降水量の日合計（時刻値の合計） | 31 | 0 |
| 降水量の月合計（日合計の合計） | 1 | 0 |
| 風速の日平均（時刻値の平均） | 31 | 0 |
| 風速の月平均（時刻値の平均） | 1 | 1 |
| 風向の日別出現回数（時刻値からの集計） | 31 | 0 |

## 原Excelの整合性確認

| 要素 | ファイル | SHA-256 | 判定 |
|---|---|---|---|
| `temperature` | `temperature.xls` | `4ce63d5afdefe298fb5c7d377dd5f07f15db387707db2a99e5ae3d3ec0b55932` | verified |
| `humidity` | `humidity.xls` | `37ac11238b1763186bfc0487ca2b1756dfca2c9abadf4eaf33f8497af1ffc879` | verified |
| `precipitation` | `precipitation.xls` | `213505005437b2c0bc84968a142793f335cf0433906b017b33e3342bf799fab0` | verified |
| `wind_speed` | `wind_speed.xls` | `f3ce98d67efab11d735be07c995b341a21940f295422fe4988d6e280f400b78c` | verified |
| `wind_direction` | `wind_direction.xls` | `ce193790fe9932edd742d1f211ac6bd94ab5b81e8de720ac6c587ab4a5f59dae` | verified |

## 特記事項

- wind_speed_m_sの時刻別欄にsource_dashが8セルある（24日4時, 24日5時, 24日7時, 29日18時, 29日24時, 30日4時, 30日5時, 30日8時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが8セルある（24日4時, 24日5時, 24日7時, 29日18時, 29日24時, 30日4時, 30日5時, 30日8時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
