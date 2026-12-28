# 南部支所観測所 2019年8月データ検証報告

## 検証結果

- 判定：合格（未知の原表記・特異値は推測せず保持）
- 生成ファイル：`data/nanbu/2019/08.yaml`
- 日数：31
- 時間観測レコード数：744
- 日別集計数：31
- YAML再読込：成功（生成直前のデータ構造と一致）
- 原ExcelのSHA-256：5ファイルすべて一致

## 観測要素別の時刻別セル件数

| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |
|---|---:|---:|---:|---|
| `temperature_c` | 744 | 742 | 2 | `source_blank`: 2 |
| `relative_humidity_percent` | 744 | 742 | 2 | `source_blank`: 2 |
| `precipitation_mm` | 744 | 744 | 0 | — |
| `wind_speed_m_s` | 744 | 742 | 2 | `source_blank`: 2 |
| `wind_direction` | 744 | 742 | 2 | `source_missing`: 2 |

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
| `temperature` | `temperature.xls` | `ec63b6ae0412c581862e44d005ba06fd03d90a88543a7b963c11fc7d4a8024a5` | verified |
| `humidity` | `humidity.xls` | `530652dc132e30d6b97a5390ea605c4ce15e270c517e3886ce4da7fe78ff993c` | verified |
| `precipitation` | `precipitation.xls` | `724d50dfc9a25666b3ef71e879f02769b475f49929ad020b0f1ff2860daee80e` | verified |
| `wind_speed` | `wind_speed.xls` | `2fe299eeaa9b7b9c3cd697744f0d98046d7aaabff5a4697e01dbf923080fd65f` | verified |
| `wind_direction` | `wind_direction.xls` | `73840482b0966c6c105902cb4275a00d30384d9bffeb0cf0e85a24f0fc678c7b` | verified |

## 特記事項

- temperature_cの時刻別欄にsource_blankが2セルある（21日13時, 30日3時）。nullとして記録した。
- relative_humidity_percentの時刻別欄にsource_blankが2セルある（21日13時, 30日3時）。nullとして記録した。
- 降水量の最大1時間値が日合計を上回る日がある（22日）。集計区間の違いかどうか確定できないため、原資料どおり記録した。
- wind_speed_m_sの時刻別欄にsource_blankが2セルある（21日13時, 30日3時）。nullとして記録した。
- 風向別出現頻度表の最多風向欄が、出現回数の最大（静穏を含む、同数は表の順で先のもの）と異なる日がある（4日, 8日, 12日, 21日）。最多風向は原資料の欄どおり記録した。
- wind_directionの時刻別欄にsource_missingが2セルある（21日13時, 30日3時）。nullとして記録した。

## 現段階での保留事項

- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。
- 空欄は0と断定せず、`null`と`source_blank`で保存した。
- 要素別帳票の年次集計シートは、月シート集計と集計方法が異なる場合があるため、年単位の正本annual-workbook-summaries.yamlへ分けて採録した。
