# 北部消防署観測所 2016年10月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/hokubu/2016/10.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 743 | 1 | `source_dash`: 1 |
| `relative_humidity_percent` | 744 | 743 | 1 | `source_dash`: 1 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 743 | 1 | `source_dash`: 1 |
| `wind_direction` | 744 | 743 | 1 | `source_dash`: 1 |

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
| `temperature` | `temperature.xls` | `f463d222fa0dd80d397a25674dab851760e663ec7402506e89035d1439b624d7` | verified |
| `humidity` | `humidity.xls` | `8dbf098c34df75edeb589f930f0935bfcb90e676fd0efab52c53f1676237f861` | verified |
| `precipitation` | `precipitation.xls` | `8852c0c799e90fded96c185ad35a104dec7fe19dd383f843cb71afdd5d335b4a` | verified |
| `wind_speed` | `wind_speed.xls` | `a78b110d42068e46ff972d9ef87db5e9e3657002af582680d50225ad92040684` | verified |
| `wind_direction` | `wind_direction.xls` | `6efbf08421a19046bcbfa1fe249c346e8ee6c51be113f41e9c66896e2fee96a8` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_dashが1セルある（11日14時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_dashが1セルある（11日14時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（29日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_dashが1セルある（11日14時）。nullとして記録した。
- wind_directionの時刻別欄にsource_dashが1セルある（11日14時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
