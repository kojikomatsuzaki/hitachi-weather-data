# 本山観測所 2025〜2014年 一括採録・検証報告（所在地変更・2014年重点検証含む）

- 実施日（JST）：2026-12-28
- 構築担当：中島ふたば／独立検収・GitHub反映：さやか／独立証跡監査：ごまちゃん／最終受入：小松崎浩司
- 対象リポジトリ：`kojikomatsuzaki/hitachi-weather-data`
- 基準 `main`：`fb91039b7cf5d76bcccaa98913405de0ee43d3fe`
- 観測所ID：`motoyama`（本山観測所）
- 公式一次資料：`https://tenki.city.hitachi.lg.jp/obs/contents/921#motoyama`（公開更新日：`2026-01-23`）
- 対象期間・要素：2025〜2014年（12年分対象）、5要素（気温・相対湿度・降水量・風速・風向）

---

## 1. 総合結果サマリ

| 項目 | 結果 |
|---|---|
| 対象年数（2025〜2014年） | 12年（うち **11年採録・自動検証合格**、**1年（2022年）を `source_unavailable` 保留**） |
| 採録済み年 | 2025, 2024, 2023, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014（11年分・55ファイル） |
| 保留年 | 2022年（公式一覧の気温ファイルリンク誤記 `20230221_00000052..xls` → `HTTP 302 /not-found`） |
| 収録規模（11年計） | 132か月、4,018日、96,432時間、年次集計正本11件 |
| 原Excel独立セル照合（11年計） | **1,438,846件照合／不一致 0件**（全11年合格） |
| 正本YAML・派生JSON整合 | **143／143組 一致**（数値キーのJSON文字列化を除き完全一致） |
| 観測所横断照合（全11年） | 新規の降水量極値発生日疑義 **0件**（既存台帳24件・28日と照合完了） |
| 既存受入データ保全 | 日立市役所・十王交流センター・北部消防署の既受入データ変更 **0行** |
| 自動テスト（`unittest`） | 142件全件合格（既存139件＋新規3件） |

---

## 2. 12年分の年次別検証報告

2025年分で帳票互換性（130,204件照合・不一致0）を先行確認した後、2014年まで遡及採録・独立検証を実施した。

| 年 | 状態 | 日数 | 時刻数 | 原セル照合件数 | 不一致 | `location_period_id`／所在地区分 | 特記事項 |
|---:|---|---:|---:|---:|---:|---|---|
| 2025 | 採録・検証合格 | 365 | 8,760 | 130,204 | 0 | `former-motoyama-junior-high-school-site` | 試行確認年。帳票互換性100%確認 |
| 2024 | 採録・検証合格 | 366 | 8,784 | 131,495 | 0 | `former-motoyama-junior-high-school-site` | うるう年 |
| 2023 | 採録・検証合格 | 365 | 8,760 | 130,463 | 0 | `former-motoyama-junior-high-school-site` | — |
| 2022 | **保留（`source_unavailable`）** | — | — | — | — | — | 気温ファイル公式リンク誤記（`..xls` → `/not-found`）のため年全体を保留 |
| 2021 | 採録・検証合格 | 365 | 8,760 | 130,197 | 0 | `former-motoyama-junior-high-school-site` | — |
| 2020 | 採録・検証合格 | 366 | 8,784 | 130,677 | 0 | `former-motoyama-junior-high-school-site` | うるう年 |
| 2019 | 採録・検証合格 | 365 | 8,760 | 130,236 | 0 | `former-motoyama-junior-high-school-site` | 7月降水量 `AD19=15`（出典版別構造疑義登録） |
| 2018 | 採録・検証合格 | 365 | 8,760 | 130,241 | 0 | `former-motoyama-junior-high-school-site` | 7月降水量 `AD19=15`（出典版別構造疑義登録） |
| 2017 | 採録・検証合格 | 365 | 8,760 | 130,713 | 0 | `former-motoyama-junior-high-school-site` | 7月降水量 `AD19=15`（出典版別構造疑義登録） |
| 2016 | 採録・検証合格 | 366 | 8,784 | 130,594 | 0 | `former-motoyama-junior-high-school-site` | うるう年。7月降水量 `AD19=15`（出典版別構造疑義登録） |
| 2015 | 採録・検証合格 | 365 | 8,760 | 130,299 | 0 | `former-motoyama-junior-high-school-site` | 7月降水量 `AD19=15`（出典版別構造疑義登録） |
| 2014 | 採録・検証合格 | 365 | 8,760 | 133,727 | 0 | **1〜7月：`motoyama-shizen-no-mura-campground`／8〜12月：`former-motoyama-junior-high-school-site`** | 複数地点年（年次集計明示）。9/5・9/6観測開始、8月降水量全欠測、7月降水量 `AD19=15` |
| **合計（11年）** | — | **4,018** | **96,432** | **1,438,846** | **0** | — | 143組（132月＋11年次） |

---

## 3. 2022年保留（`source_unavailable`）の詳細と根拠

- **現象**：公式一覧ページ（`https://tenki.city.hitachi.lg.jp/obs/contents/921`、公開更新日 `2026-01-23`）の本山観測所2022年気温リンクが `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20230221_00000052..xls`（拡張子直前のドットが重複）となっており、アクセスすると `HTTP/2 302` で `https://tenki.city.hitachi.lg.jp/not-found` へリダイレクトされる。
- **適用規定**：`docs/collection-policy.md` §2・§3.4 および `metadata/collection-status.yaml` の `batch_protocol.on_source_unavailable: hold_year_and_continue`。
- **処置**：
  1. 未掲載の推測URL（単一ドット等）へのアクセス・取得は一切行わない。
  2. 欠測と取得不能を混同せず、2022年全体を保留（`batch_held_years: [2022]`）として `metadata/collection-status.yaml` に理由を明記した。
  3. 2022年の出典マニフェスト・正本YAML・派生JSON・`index.json` エントリは生成していない。

---

## 4. 観測地点変更・2014年重点検証報告

### 4.1 公式一次資料に基づく所在地履歴（`metadata/stations/motoyama.yaml`）

公式一覧ページ `#motoyama` の記載を直接確認した：

> 本山観測所は、2011年まではあかさわ山荘、2014年7月まではもとやま自然の村キャンプ場、2014年8月以降は旧本山中学校敷地です。

これに基づき、`docs/data-model.md` §7.2 に準拠した `location_periods` を定義した。正確な移転日および各施設の住所・緯度・経度・標高は公式一次資料で未確認のため推測補完せず、`null` または未確定として明記している。

| `id` | `name_ja` | `from` | `to` | 対象収録範囲（今回） |
|---|---|---|---|---|
| `akasawa-sanso` | あかさわ山荘 | `2000-01` | `2011-12` | 今回対象外（2013年以前） |
| `motoyama-shizen-no-mura-campground` | もとやま自然の村キャンプ場 | `2012-01` | `2014-07` | **2014年1〜7月** |
| `former-motoyama-junior-high-school-site` | 旧本山中学校敷地 | `2014-08` | `null` | **2014年8〜12月、2015〜2021年、2023〜2025年** |

### 4.2 2014年の地点区分と年次集計への反映

- **月別正本YAML（`data/motoyama/2014/01.yaml`〜`12.yaml`）および派生JSON（`docs/data/motoyama/2014/01.json`〜`12.json`）**：
  - 1〜7月：`dataset.location_period_id = "motoyama-shizen-no-mura-campground"`
  - 8〜12月：`dataset.location_period_id = "former-motoyama-junior-high-school-site"`
- **年次集計正本（`data/motoyama/2014/annual-workbook-summaries.yaml`）および派生JSON**：
  - 単一の `location_period_id` は付与せず、`dataset.spans_multiple_location_periods: true` と `dataset.location_periods`（1〜7月：`もとやま自然の村キャンプ場`、8〜12月：`旧本山中学校敷地`）を明示した。
  - `notes` に複数地点にまたがる年であること、および原資料の年次集計値を恣意的に分割・再計算せずそのまま保持した旨を自動記録した。
- **Webインデックス（`docs/data/motoyama/index.json`）**：
  - 月別・年次の各エントリへ `location_period_id` および `spans_multiple_location_periods`／`location_periods` を自動伝播し、利用者が地点変更を直接識別できるようにした。

### 4.3 移転事象（2014年8月）と観測装置更新（2014年8月27日）の分離管理および2014年原Excel実測

`metadata/stations/motoyama.yaml` の `observation_history` において、2014年8月の移転（`station_relocated_reported`）と2014年8月27日の観測装置更新（`equipment_updated_reported`）を別個のイベントとして記録した。

2014年原Excel全5ファイルの直接確認結果は以下の通りである（十王・北部消防署の8月27日17時開始とは異なり、本山では9月5日・6日から開始している）：

| 要素 | 1〜8月の状況 | 最初の有効な時刻別観測値 | 9〜12月および特記事項 |
|---|---|---|---|
| `precipitation_mm` | 1/1 1時〜7/10 11時まで観測あり（途中欠測あり）。**8月は全時刻欠測（有効0時間）** | 通年（再開は `2014-09-05` 24時欄 `1.0mm`） | 9〜12月観測あり（有効時間：9月189、10月503、11月720、12月733） |
| `temperature_c` | 1〜8月は全時刻空欄／ハイフン（有効0時間） | **`2014-09-05` 18時欄（`22.8℃`）** | 9/1〜4の日平均エラー値 `7` に `suspected_placeholder_pre_observation`、9/5に `aggregate_includes_pre_observation_period` を付与 |
| `wind_direction` | 1〜8月は全時刻空欄／ハイフン（有効0時間） | **`2014-09-05` 18時欄（`静穏`=`CALM`）** | 9/5に `aggregate_includes_pre_observation_period` を付与 |
| `relative_humidity_percent` | 1〜8月は全時刻空欄／ハイフン（有効0時間） | **`2014-09-06` 1時欄（`97.5%`）** | 9/1〜5の日平均エラー値 `7` に `suspected_placeholder_pre_observation` を付与（9/6は1時欄から全24時間観測のため開始前フラグなし） |
| `wind_speed_m_s` | 1〜8月は全時刻空欄／ハイフン（有効0時間） | **`2014-09-06` 1時欄（`0.0m/s`）** | 9/1〜5の日平均エラー値 `7` および9月月平均 `wind.mean_speed_m_s` のエラー値 `7` に `suspected_placeholder_pre_observation` を付与 |

---

## 5. 原資料構造疑義の出典版別登録（2019〜2014年）

全11年・55ファイルの全月シート構造・重複日付欄を検査した結果、シート順序の異常は0件であった一方、**2019〜2014年の全6年分の7月降水量シート（`７月`）の16日行（`A19=16`）において、重複日付欄（`AD19`）が `15` と誤記されている**ことを確認した。

北部消防署採録（PR #13）で確立した原則に従い、ハードコード例外を追加せず、各年の出典マニフェスト（`metadata/sources/motoyama-{2019..2014}.yaml`）に SHA-256・原セル拘束の `source_structure_findings` として登録し、月別正本YAML（`data/motoyama/{2019..2014}/07.yaml`）に保持した。

---

## 6. 共通処理の改善（独立コミット）

本山観測所固有のハードコードを一切行わず、以下の共通処理改善を独立コミット（`6bb06fed000078ce5b9201cda3d1a48d78663f01`）として実施した：

1. **年次集計の所在地期間解決・検証（`scripts/import_other_station_year.py`, `scripts/verify_other_station_year.py`）**：
   - `resolve_year_location_periods(station, year)` を取込側・検証側それぞれに独立実装。
   - 単一地点年は `dataset.location_period_id`、複数地点年は `dataset.spans_multiple_location_periods: true` と `dataset.location_periods` および注記を自動出力・検証。
   - 既受入の北部消防署2014〜2025年年次集計正本については `LEGACY_ANNUAL_LOCATION_PERIOD_ID_OPTIONAL` により不変互換を維持。
2. **要素別開始日時のメタデータ駆動対応（`first_valid_hourly_observation.by_element`）**：
   - 観測開始日時が要素ごとに異なる年でも、日別・年次集計の `suspected_placeholder_pre_observation`／`aggregate_includes_pre_observation_period` を要素別に厳密付与できるよう拡張（従来形式と完全後方互換）。
3. **Web派生 `index.json` への所在地期間伝播（`scripts/generate_web_data.py`）**：
   - 正本YAMLの `dataset` に存在する `location_period_id`／`spans_multiple_location_periods`／`location_periods` を `docs/data/<station_id>/index.json` へ自動反映。
4. **回帰テスト追加（`tests/test_other_station_guards.py`）**：
   - 複数地点年の年次所在地解決・注記・検証・レガシー互換・要素別開始日時の3テストを追加（全142テスト合格）。

---

## 7. 検証範囲の境界

- **構築担当（中島ふたば）が確認・固定した範囲**：公式一次資料からの原Excel取得（HTTP/2 200・Content-Length/ETag一致・SHA-256固定）、11年分55ファイルの取込・派生生成、原セル独立照合（1,438,846件・不一致0）、正本・派生143組一致確認、横断照合、全142ユニットテスト実行、既存受入データ不変確認。
- **未実施（独立検収・独立監査・CIの責務）**：別環境での原Excel独立再取得・原セル全件照合の再実行、GitHubへのpush・PR作成・GitHub Actions CI実行、固定証跡の独立監査、オーナー最終受入。

---

## 8. 独立検収指摘への対応（再提出）

独立検収（2026-12-28 JST）の指摘事項 `AUD-MOTOYAMA-01`〜`03` に対し、観測値・集計値・出典55件および既受入データを一切変更せず（2022年は保留を維持）、共通処理・テスト・Web表示・データモデル文書を独立コミットとして修正した。

1. **`AUD-MOTOYAMA-01`（要素別開始来歴・品質フラグの独立検証強化）**：
   - 取込側（`scripts/import_other_station_year.py`）と検証側（`scripts/verify_other_station_year.py`）双方に `validate_first_valid_hourly_observation` を独立実装し、`by_element` の型・`element_ids` とのキー完全一致（暗黙フォールバック禁止）・対象年内の実在日付・時刻範囲（`1..24`、bool拒否）・代表値との最早一致を厳格検証。十王・北部の `by_element` なし形式は互換維持。
   - 検証側の月別・年次照合で `dataset.quality_provenance`（`by_element` 含む）の全項目、原Excelの要素別最初の有効時刻別観測値（開始前月0件・開始月の一致）、および日別・月別（`suspected_placeholder_monthly_paths` 含む）・年次（`daily_values`・`summary_rows`・`frequency_rows`）の要素別品質フラグを独立に全件検証。
2. **`AUD-MOTOYAMA-02`（年次・月次所在地メタデータの矛盾キー・`null` 拒否）**：
   - 検証側でキー未存在と `null` 値を厳密に区別し、単一地点年への `location_periods`／`spans_multiple_location_periods` 併記（`false`・`null`・空配列含む）、複数地点年への `location_period_id` 併記（`null` 含む）、所在地履歴未定義観測所への所在地キー混入を拒否。北部既受入年次のキー未存在のみ互換維持し、`null` や誤IDは拒否。
3. **`AUD-MOTOYAMA-03`（Web表示の所在地日本語名・複数地点年注記・データモデル文書）**：
   - `scripts/generate_web_data.py` を拡張し、観測所メタデータから解決した日本語名称 `location_period_name_ja` を `docs/data/motoyama/index.json` へ出力（既受入観測所の `index.json`・`stations.json`・本山の月別／年次JSONは不変）。
   - `docs/index.html`・`docs/app.js` を更新し、画面側のハードコードなしで月選択時の観測地点名（例：2014年7月「もとやま自然の村キャンプ場」、8月「旧本山中学校敷地」）および年次集計リンク付近の複数地点年注記を表示（他観測所・所在地未定義・既受入索引と後方互換、`node --check docs/app.js` 通過）。
   - `docs/data-model.md` §7.2・§7.3 に年次所在地メタデータ規則、`by_element` 規則、および既受入観測所を再生成した場合の差分影響（暗黙変更禁止）を明記。
4. **再提出時の再検証結果**：
   - 原Excel独立照合（全11年・55ファイル）：**1,480,750件／不一致0**（初回1,438,846件から +41,904件の独立検証項目を追加）。
   - 正本YAML・派生JSON意味的一致：**143/143組一致**。
   - 観測値・集計値・出典マニフェスト55件の前回提出（`9ef8c57`）からの差分：**0行**。
   - 既受入データ（日立市役所・十王・北部）の基準 `main`（`fb91039`）からの差分：**0行**。
   - 全自動テスト：**146件全件合格**（`AUD-MOTOYAMA-01`〜`03` の回帰テスト4件を追加）。
