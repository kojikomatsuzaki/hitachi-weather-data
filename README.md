# 日立市天気相談所 観測データアーカイブ

日立市天気相談所が公開する**日立市内の観測所の気象観測データ**を、機械可読な形式で整理・保存する非公式のデジタルアーカイブです。1953年以降の年別観測資料を、観測所・年代による違いを保持しながら採録しています。

**[観測データを見る（Web版）](https://kojikomatsuzaki.github.io/hitachi-weather-data/)**

## 現在の収録対象

受入済み収録範囲です。各年の1月〜12月を収録していますが、すべての観測要素・時刻に値が存在することを意味しません。

<!-- coverage:begin -->
日立市内7観測所・216観測所年を収録しています。

| 観測所 | 収録年 | 2013年以前の掲載要素 | 保留年 |
| --- | --- | --- | --- |
| 日立市役所観測所 | 1953–2017年・2019–2025年（72年分） | [年別掲載要素一覧](https://kojikomatsuzaki.github.io/hitachi-weather-data/city-hall-coverage.html) | 2018年（[風向資料の確認待ち](https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/metadata/source-anomalies/hitachi-city-hall-2018-wind-direction.yaml)） |
| 十王交流センター観測所 | 2008–2025年（18年分） | 降水量 | なし |
| 北部消防署観測所 | 2000–2025年（26年分） | 降水量 | なし |
| 本山観測所 | 2000–2021年・2023–2025年（25年分） | 2000年・2012–2013年：降水量、2001–2011年：気温・降水量 | 2022年（[気温資料の取得不能](https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/metadata/collection-status.yaml)） |
| 西部支所観測所 | 2000–2025年（26年分） | 降水量 | なし |
| 諏訪スポーツ広場観測所 | 2002–2021年・2023–2025年（23年分） | 降水量 | 2022年（[降水量資料の取得不能](https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/metadata/collection-status.yaml)） |
| 南部支所観測所 | 2000–2025年（26年分） | 2000年：降水量、2001–2013年：気温・降水量・風速・風向 | なし |
<!-- coverage:end -->

日立市役所の掲載要素は年によって異なります。市役所以外の6観測所の2014年以降の掲載要素は気温・相対湿度・降水量・風速・風向です。ただし2014年8月27日の観測装置更新前は、降水量のみの記録です。

### 採録保留・観測条件の変更

- 保留年と理由は上表から確認できます。
- 諏訪スポーツ広場：2000–2001年は公式一覧の掲載対象外。
- 北部消防署：2026年2月17日の南静公園への移転・日高観測所への改称後との観測系列の継続性は未確認。
- 本山：観測地点の移転に伴う来歴を区別して記録しています。移転日の資料間の相違も保全しています。

収録表は `python scripts/generate_station_coverage.py` で正本・収録状況メタデータから生成します。直接編集せず、更新後に `--check` を実行してください。

収録年、掲載要素、保留理由、観測条件の詳細は[収録状況の正本YAML](metadata/collection-status.yaml)および[観測所メタデータ](metadata/stations/)で確認できます。

## データ出典

一次資料は[日立市天気相談所](https://tenki.city.hitachi.lg.jp/)の公式公開資料です。

| 対象 | 公式ページ |
| --- | --- |
| 日立市役所観測所 | [気象観測データ（日立市役所）](https://tenki.city.hitachi.lg.jp/obs/contents/919) |
| その他6観測所 | [1時間値観測データ：その他の観測所](https://tenki.city.hitachi.lg.jp/obs/contents/921) |

原Excelは再配布条件を確認中のためリポジトリには収載せず、ファイルURL・取得日・SHA-256などを出典マニフェストに記録します。市役所の過去資料における複数配布版の採用基準は[採録方針](docs/collection-policy.md)を参照してください。

## データの利用

| 内容 | 保存場所 | 役割 |
| --- | --- | --- |
| 観測データ | [`data/`](data/) | アーカイブの正本YAML（観測所・年・月単位、年次集計等） |
| 観測所・収録状況・出典 | [`metadata/`](metadata/) | 観測所の来歴、収録範囲、[出典マニフェスト](metadata/sources/) |
| 表示用データ | [`docs/data/`](docs/data/) | 正本から生成したJSON。[観測所一覧JSON](docs/data/stations.json)から各観測所のインデックスを参照 |
| 検証記録 | [`reports/`](reports/) | 原資料照合、独立検収・受入等の報告 |
| 取得・変換・検証処理 | [`scripts/`](scripts/) | 正本・派生物の生成と検証 |

Web版では観測所・年月日・観測時刻を指定して閲覧できます。観測要素ごとの記録間隔は異なり、選択時刻に観測予定のない要素の値は補いません。

## 採録と更新の方針

- 原資料の記録を忠実に保持し、空欄・欠測・未提供・観測対象外を区別する。
- 時刻別観測値と原資料の集計値を区別し、異なる集計方法を混同しない。
- 観測所の移転・改称・機器更新を来歴として記録し、系列の継続性を推測で補わない。
- 原資料に疑義があっても値を書き換えず、[疑義台帳](metadata/anomaly-register.yaml)と[横断照合結果](reports/cross-station-validation.md)に記録する。
- 原則として月1回、公式年別資料の公開状況を確認する。毎時・毎日のリアルタイム収集は行わない。
- 新規採録・訂正版は独立検収とオーナー受入を経て公開する。

詳しくは[採録方針](docs/collection-policy.md)・[実行安全性](docs/execution-safety.md)を参照してください。

### 原Excelの保存値と表示書式

Excelの数値セルが保持する内部値と、表示書式（例：`0.0`）を区別します。
原資料の保存値を正本YAMLに保持し、表示のためだけに丸めて保存し直すことはありません。
観測精度・測器の分解能・表示書式は同義ではありません。

- 原Excelの書式調査：[`scripts/audit_source_formats.py`](scripts/audit_source_formats.py)（出典SHA-256照合後、シート・セル位置・型・表示書式を記録）。
- 書式メタデータの正本：[`metadata/source-formats/`](metadata/source-formats/)。確認済みのメタデータから表示用JSONを生成します。
- Webでは、原セルと正本の対応・数値が確認済みで、対応済みの固定小数点書式に限って表示を整えます。未確認・標準書式などは推測で丸めません。保存値・グラフの座標は変更しません。

初回確認は本山観測所2011年の気温・降水量です。6月1日1時の気温の内部値 `7.769999980926514` は、原Excelの書式 `0.0` に従い **7.8℃** と表示します。
市役所1953年は原ZIP8件を照合し、4冊の書式を調査、残る4冊は原Excelの直接解析に失敗したため未確認です。全7観測所・全年の書式調査は段階的に行います。調査手順・適用範囲・未確認事項は[原Excel書式の調査方針](docs/source-format-audit.md)を参照してください。


## 検証・再生成

v.26では[PR #21](https://github.com/kojikomatsuzaki/hitachi-weather-data/pull/21)による5観測所・68観測所年の遡及採録を受け入れました。[正式の原資料検証](https://github.com/kojikomatsuzaki/hitachi-weather-data/actions/runs/52530217740)では117原Excel・原セル3,203,001件を照合（不一致0）し、4観測所年の再生成と横断検証で107ファイルの差分がないことを確認しました。北部消防署の再生成不変性は既受入インデックスの保護のため未立証です（原セル照合とは別の検査）。

年指定の取得・検証・再生成コマンド、年代別の処理、原資料の個別事例および過去の検収実績は[採録・検証の履歴と再生成手順](COLLECTION-HISTORY.md)に保全しています。再生成は作業ブランチで行い、既受入資料を無条件に上書きしないでください。

- [検証ワークフロー（GitHub Actions）](https://github.com/kojikomatsuzaki/hitachi-weather-data/actions)
- [リリース履歴](https://github.com/kojikomatsuzaki/hitachi-weather-data/releases)

## 注意事項

本リポジトリは日立市天気相談所の公式リポジトリではありません。公開データの権利および利用条件は、出典元の定めに従います。
