# 北部消防署観測所（hokubu）2024〜2014年 一括遡及採録 検証報告書

- 作成日（JST）：2026-12-27
- 構築・自動検証担当：中島ふたば
- 独立検収・GitHub反映担当：さやか（未実施）
- 独立証跡監査担当：ごまちゃん（未実施）
- 最終受入：小松崎浩司（未実施）
- 対象リポジトリ：`kojikomatsuzaki/hitachi-weather-data`
- 基準 `main` コミット：`e8a9f30162184d071836de434a3a86c5c5d70e17`
- 作業ブランチ：`feat/hokubu-2024-2014-backfill`
- 対象観測所：北部消防署観測所（`station_id: hokubu`、暫定ID）
- 対象期間：2024〜2014年（11年分、5要素：気温・相対湿度・降水量・風速・風向）
- 対象外：2013年以前、および2026年2月17日の移転・改称（南静公園・日高観測所）後のデータ連結

## 1. 先行した共通処理の改善（観測データと分離コミット）

1. **`KNOWN_DUPLICATE_DAY_EXCEPTIONS` の観測所IDスコープ限定（`ee4e9ca`）**
   - `scripts/import_other_station_year.py` および `scripts/verify_other_station_year.py` において、7月降水量シート16日重複欄の既知誤記（`A19=16`, `AD19=15`）を `(station_id, year, ...)` で限定した。
2. **`location_periods` と `location_period_id` の共通処理整合（`ee4e9ca`）**
   - `resolve_location_period_id(station, year, month)` を実装し、`station.location_periods` とトップレベル `location_periods` の双方に対応。月内移転・重複・範囲外・逆転期間を拒否し、新規採録する全132月次YAMLへ `dataset.location_period_id: hokubu-fire-station` を付与した（既存の受入済みデータ `hokubu` 2025年分は未変更のまま互換維持）。
3. **2014年8月27日観測装置更新検証のメタデータ駆動化（`ee4e9ca`）**
   - `verify_other_station_year.py` の `juo-community-center` 固定分岐を廃止し、`metadata/stations/<station>.yaml` の `observation_history` から `first_valid_hourly_observation` および `suspected_placeholder_monthly_paths` を解決する方式へ移行した。
4. **証跡パッケージ生成器のマージコミット安全拒否とCI組込み（`e47c977`）**
   - `scripts/package_audit_evidence.py` で `git rev-list --merges` によりマージコミットを含む範囲を安全に拒否するガードおよび回帰テストを追加し、`config/verification-expectations.yaml` の `unit.additional_files` に `test_package_audit_evidence.py` を追加した。
5. **旧HTTP取得不具合の過去採録影響検証計画の策定（`2c89e43`）**
   - 既存データを一切変更しない読み取り専用の検証計画を `reports/plan-legacy-http-fetch-impact-verification.md` に作成した。
6. **実データ検証で判明した2件の構造差への共通処理対応（`0f606e5`）**
   - **2019年湿度ファイルのシート順入替**：`build/source-hokubu-2019/humidity.xls` のシート10・11が `'12月'`・`'11月'` の順に入れ替わっていたため、取込・検証双方で正規化シート名（NFKC `{month}月`）による一意解決（重複・欠落時は即拒否）＋行0題字年月照合へ改善した。
   - **2014〜2016年7月降水量の重複欄誤記**：原Excel直接確認により、`hokubu` の2014・2015・2016年7月降水量シート（`'７月'`）に `A19=16`, `AD19=15` の同一誤記が存在することを確認（2017〜2019年には誤記なし）。`KNOWN_DUPLICATE_DAY_EXCEPTIONS` に `("hokubu", year, 7, "precipitation", 29, 16, 15)`（`year in (2014, 2015, 2016)` 限定）を追加し、2017〜2019年や未登録観測所が引き続き拒否される回帰テストを追加した。

## 2. 原資料取得・HTTP完全性検証結果（全11年・55ファイル）

- 公式一覧ページ：`https://tenki.city.hitachi.lg.jp/obs/contents/921`（更新日 `2026-01-23`、103,869 bytes）
- 2022〜2014年の相対URLリンク（`/storage/uploads/files/...`）は `urljoin` で公式オリジンへ正規化して取得した。
- 全55ファイル（11年×5要素）について以下を全件確認した：
  - `HTTP 200`、`url_effective == 公式URL`、`Content-Range` ヘッダなし
  - 取得バイト数 == `Content-Length` == Apache `ETag` 16進サイズ表記、かつ 64 MiB 上限以内
  - SHA-256 を算出し、`metadata/sources/hokubu-2024.yaml`〜`hokubu-2014.yaml` に記録（原Excel自体はリポジトリ・提出ZIPへ未収録）

## 3. 年次別 全セル照合・YAML/JSON意味的一致結果

| 年 | 要素数 | 採録状況 | 原セル照合件数 | 不一致 | YAML/JSON一致 | 特記事項 |
| --- | ---: | --- | ---: | ---: | --- | --- |
| 2024 | 5 | 完了 | 130,560 | 0 | 13/13 一致 | うるう年、`location_period_id: hokubu-fire-station` |
| 2023 | 5 | 完了 | 130,246 | 0 | 13/13 一致 | 異常なし |
| 2022 | 5 | 完了 | 130,202 | 0 | 13/13 一致 | 異常なし |
| 2021 | 5 | 完了 | 130,206 | 0 | 13/13 一致 | 異常なし |
| 2020 | 5 | 完了 | 130,560 | 0 | 13/13 一致 | うるう年 |
| 2019 | 5 | 完了 | 130,198 | 0 | 13/13 一致 | 湿度ファイルのタブ順が `'12月'`・`'11月'` 入替（正規化シート名解決＋題字照合で正常処理） |
| 2018 | 5 | 完了 | 130,201 | 0 | 13/13 一致 | 異常なし |
| 2017 | 5 | 完了 | 130,210 | 0 | 13/13 一致 | 異常なし |
| 2016 | 5 | 完了 | 130,576 | 0 | 13/13 一致 | うるう年、7月降水量 `AD19=15`（出典版別 `source_structure_findings` 保全） |
| 2015 | 5 | 完了 | 130,254 | 0 | 13/13 一致 | 7月降水量 `AD19=15`（出典版別 `source_structure_findings` 保全） |
| 2014 | 5 | 完了（重点検証） | 134,695 | 0 | 13/13 一致 | 8月27日観測装置更新（詳細は第4節）、7月降水量 `AD19=15`（出典版別 `source_structure_findings` 保全） |
| **合計** | **55ファイル** | **全11年完了（保留0年）** | **1,437,908** | **0** | **143/143 一致** | 全132月次YAMLで `location_period_id: hokubu-fire-station` を確認 |

## 4. 2014年 重点検証結果（原Excel直接確認）

十王交流センター2014年の前提を流用せず、北部消防署2014年の原Excel全5ファイルを直接確認した。

- **降水量（`precipitation.xls`）**：2014年1月1日1時欄（`0.0`）から通年観測（1〜8月の有効時刻数は順に 744, 672, 744, 720, 552, 720, 684, 733）。7月シート（`'７月'`）に `A19=16`, `AD19=15` の重複欄誤記あり。
- **気温・相対湿度・風速・風向（4要素）**：
  - 1〜7月は全時刻が空欄またはハイフン表記（有効時刻数 0）。
  - 最初の有効な時刻別観測値は、4要素すべて **2014年8月27日17時欄**（気温 `21.4℃`、相対湿度 `77.6%`、風速 `1.2 m/s`、風向 `北北東`）。8月の有効時刻数は各104件（8月27日17時〜31日24時）。
  - 1〜7月の月平均行には Excel エラーコード `7`（`#DIV/0!`）、風速極値欄には `42`（`#N/A`）が残存。さらに8月風速シート（`'８月'`）の月平均行・平均風速列（行34・列25）にも `ctype=5, value=7`（`#DIV/0!`）が残存することを直接確認した。
  - 上記一次確認に基づき、`metadata/stations/hokubu.yaml` の `2014-08-27` 履歴へ `first_valid_hourly_observation` および `suspected_placeholder_monthly_paths: [wind.mean_speed_m_s]` を追記し、原値を改変せず品質フラグ `suspected_placeholder_pre_observation` を付与した。

## 5. 観測所横断照合・既存データ保全・自動テスト結果

- **観測所横断照合（`scripts/verify_cross_station.py`）**：2024〜2014年の全11年を実行。新規疑義検出は **0件**、既存疑義台帳 **24件** は変更せず保全（`scans` に北部11年分の検査履歴を追記）。
- **既存受入済みデータ保全**：基準 `e8a9f30` に対し、`data/hitachi-city-hall`、`data/juo-community-center`、`data/hokubu/2025`、`docs/data/index.json`、`docs/data/juo-community-center`、`docs/data/hokubu/2025` の差分は **0行**。
- **自動テスト**：`python3 -m unittest discover -s tests -v` を実行し、全 **138テスト合格（OK）**。

## 6. 実行環境差分および実施済み・未実施の境界

- **ローカル実行環境**：Python `3.11.2` / PyYAML `6.0` / xlrd `2.0.1`（GitHub Actions 想定環境と Python/PyYAML のマイナー版差があり得るため、CI上での再確認が必要）。
- **実施済み（中島ふたば）**：共通処理6課題の修正・回帰テスト、原Excel全55件のHTTP完全性・SHA-256確認、2024〜2014年全11年の正本YAML・派生JSON・月次検証報告の生成、原セル全1,437,908件照合（不一致0件）、YAML/JSON意味的一致143組照合（不一致0件）、2014年原Excel独立重点検証、観測所横断照合、既存受入データ不変確認、単体テスト138件全件合格、証跡パッケージ・GitHub反映パッケージ生成。
- **未実施（後続担当）**：GitHubへのPush・PR作成・CI（GitHub Actions）実行・GitHub読み戻し検証・独立検収（さやか）、独立証跡監査（ごまちゃん）、最終受入・マージ（小松崎浩司）。


## 7. 独立検収指摘（AUD-HOKUBU-BACKFILL-01〜04）への対応記録（2026-12-28 再提出）

初回提出（`e8e9378`）に対する独立検収報告（さやか、2026-12-28）の指摘4件および監査パッケージ拡充要件を以下のとおり解消した。

1. **AUD-HOKUBU-BACKFILL-01（出典版別 `source_structure_findings` への移行）**
   - `KNOWN_DUPLICATE_DAY_EXCEPTIONS` から北部消防署2014〜2016年のハードコード例外を完全に除去し（十王2013〜2019年の旧例外・既受入注記は不変）、取込・検証双方の構造疑義検証を観測所・出典版駆動へ一般化した。
   - `metadata/sources/hokubu-{2014,2015,2016}.yaml` および `data/hokubu/{2014,2015,2016}/07.yaml`・`docs/data/hokubu/{2014,2015,2016}/07.json`・月次検証報告に、各年降水量原ExcelのSHA-256、`７月`、`A19=16.0` / `AD19=15.0`、理由、検知日時を構造化した `source_structure_findings` を保全し、矛盾していた旧注記文言（2014〜2019年表記）を除去した。
   - 修正前（`e8e9378`）との全11年比較により、変更ファイルは2014〜2016年7月の正本・派生・報告・出典マニフェスト12ファイルのみであり、全観測値・時刻・日別集計・月別集計・年次集計値が100%不変であることを確認した。
2. **AUD-HOKUBU-BACKFILL-02（新規採録の `location_period_id` 必須検証）**
   - `verify_other_station_year.py` で `location_periods` を定義する観測所は `dataset.location_period_id` の検証を必須化し、欠落・空値・不一致を不一致として検出、異常メタデータ（範囲外・重複等）を停止するように修正した。既受入の `("hokubu", 2025)` 未付与のみ明示的互換定数 `LEGACY_LOCATION_PERIOD_ID_OPTIONAL` で許容し、既存データは不変とした。
3. **AUD-HOKUBU-BACKFILL-03（非祖先 `base` の安全拒否と複数年証跡パッケージ対応）**
   - `package_audit_evidence.py` に `git merge-base --is-ancestor` による祖先関係検証を追加し、分岐履歴を拒否する回帰テストを追加した。
   - さらに `--years` および `--extra-evidence` オプションを追加し、一括採録検証報告書（`reports/validation-hokubu-2024-2014.md`）、旧HTTP検証計画（`reports/plan-legacy-http-fetch-impact-verification.md`）、全11年分の出典マニフェスト、`metadata/collection-status.yaml` を監査ZIPおよび集約Markdownへ確定コミットから直接収録した。
4. **AUD-HOKUBU-BACKFILL-04（検証側の月シート題字検証補強）**
   - `verify_other_station_year.py` に `validate_month_sheet_title` を導入し、検証側でも正規化シート名に加えて行0題字の観測所断片・要素名・年・月を照合し、矛盾時に停止するよう補強・回帰テストを追加した。
