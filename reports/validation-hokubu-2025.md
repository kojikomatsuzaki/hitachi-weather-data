# 北部消防署観測所 2025年分 試行採録・検証報告書

- 観測所ID: `hokubu`（暫定採用。施設名・所在地に依存しない観測系列識別子）
- 観測所名: 北部消防署観測所
- 対象年: 2025年（5要素: 気温・相対湿度・降水量・風速・風向）
- 基準 `main` コミット: `27cea6a`
- 先行する共通処理安全修正コミット: `8c817a5`（`scripts/other_station_safety.py` のHTTPレスポンス完全性検証）
- 構築・ローカル検証担当: 中島ふたば
- 事前調査・引継ぎ: 結城つむぎ
- 独立検収・GitHub反映・CI確認担当: さやか（未実施・引継ぎ待ち）
- 証跡監査担当: ごまちゃん（未実施・引継ぎ待ち）
- 最終受入: 小松崎浩司

## 1. 実行環境とCI環境の差異

ローカル実行環境と既存CI定義（`.github/workflows/verification-tests.yml`・`requirements.txt`）のバージョン差を以下に明記する。

| 項目 | ローカル実行環境（本検証） | 既存CI環境（参考） |
| --- | --- | --- |
| Python | 3.11.2 | 3.12.16（ワークフロー設定） |
| PyYAML | 6.0 | 6.0.3（`requirements.txt`） |
| xlrd | 2.0.1 | 2.0.1 |
| openpyxl | 3.1.5 | 3.1.5 |
| jsonschema | 4.23.0 | 4.23.0 |
| Git | 2.39.5 | GitHub-hosted runner |

## 2. 原資料の取得・完全性検証とSHA-256

公式一覧ページ `https://tenki.city.hitachi.lg.jp/obs/contents/921`（ページ更新日: `2026-01-23`、アンカー: `#hokubu`）から2025年分の5要素リンクを特定した。

なお、本ローカル環境では外部HTTPSプロキシ経由のPython `urllib`（HTTP/1.1）通信が約255KB付近で途中切断される事象が発生し、コミット `8c817a5` で追加した `fetch_official_bytes` の `Content-Length` 照合がこれを異常として検知・停止した（不完全なデータのマニフェスト書込みは抑止された）。その後、`curl`（HTTP/2）で全5ファイルを再取得し、全件についてHTTPレスポンスヘッダの `Content-Length` と実ファイルサイズの一致、および独立取得済みファイルとのSHA-256完全一致を確認したうえで、`metadata/sources/hokubu-2025.yaml` を生成した。

| 要素 | 公式URL | バイト数（Content-Length一致） | SHA-256 |
| --- | --- | ---: | --- |
| `temperature` | `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20260123_00000031.xls` | 273,920 | `236bbf12e822da625220325f5985e39f7dc8d7d889ae4da2849405ad8d2686f0` |
| `humidity` | `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20260123_00000032.xls` | 370,688 | `864669ecb84035d7b8fc86f5539353a1a456d8e96ea84b07f7eea5a4e2f604a8` |
| `precipitation` | `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20260123_00000033.xls` | 246,272 | `05fb902a05c16765ddc9a733a8bc3f6d2236be72622d3a5251d5a4bf7e5ca7f5` |
| `wind_speed` | `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20260123_00000034.xls` | 274,432 | `f7b10b414b83753abda060541cbc7872735c5ece1ee81e6fe07668b3c31af8d0` |
| `wind_direction` | `https://tenki.city.hitachi.lg.jp/storage/uploads/files/20260123_00000035.xls` | 933,888 | `05c84f83364cea9dcb3fa840c6ae7de6660e2170c9819febd7e4e132f8333864` |

※原Excelファイルはリポジトリおよび受渡しパッケージには格納していない。

## 3. 生成成果物

- 観測所メタデータ: `metadata/stations/hokubu.yaml`
- 出典マニフェスト: `metadata/sources/hokubu-2025.yaml`
- 収録計画YAML更新: `metadata/collection-status.yaml`（`hokubu_pilot` および `hokubu` の試行採録状況を追記。既受入観測所は未変更）
- 正本YAML（13件）: `data/hokubu/2025/01.yaml` 〜 `12.yaml`、`data/hokubu/2025/annual-workbook-summaries.yaml`
- 月別検証報告（12件）: `reports/validation-hokubu-2025-01.md` 〜 `12.md`
- 派生JSON（14件＋一覧1件）: `docs/data/hokubu/2025/01.json` 〜 `12.json`、`docs/data/hokubu/2025/annual-workbook-summaries.json`、`docs/data/hokubu/index.json`、`docs/data/stations.json`
- 横断照合結果: `reports/cross-station-validation.md`、`reports/cross-station-validation.yaml`、`metadata/anomaly-register.yaml`

## 4. 検証結果（実施済み／未実施の明確な区分）

### 4.1 実施済み検証（ローカル環境）

| 検証項目 | コマンド／手法 | 結果 |
| --- | --- | --- |
| 原セル全件照合 | `python3 scripts/verify_other_station_year.py --station hokubu --year 2025` | 照合件数 `130,263`、不一致 `0` |
| 正本YAML・派生JSON意味的一致 | 13組の全キー・全値（JSONキー文字列化正規化後）を再帰比較 | `13/13` 完全一致（不一致 `0`）、時間別 `8,760` 件・日別集計 `365` 件 |
| 観測所間横断照合 | `python3 scripts/verify_cross_station.py --detect-station hokubu --year 2025 --checked-at 2026-12-27T14:00:00+09:00 --register-detected` | 検出 `0` 件／台帳 `24` 件（照合 `28` 日、観測値未変更） |
| 既受入データ回帰検証 | `git diff 27cea6a -- data/hitachi-city-hall data/juo-community-center metadata/stations/juo-community-center.yaml docs/data/index.json docs/data/juo-community-center` | 差分 `0` 行（既受入データへの影響なし） |
| 自動テストスイート | `python3 -m unittest discover -s tests -v` | 全テスト合格（詳細ログは監査証跡パッケージに同梱） |

### 4.2 未実施検証（独立検収担当へ引継ぎ）

本ローカル環境にはGitHub認証情報（`gh`・PAT・SSH鍵）が存在しないため、以下は未実施である。独立検収担当（さやか）によるGitHub反映・PR作成後に補完する。

- GitHub上へのPush・PR作成後の読み戻し検証
- GitHub Actions（`verification-tests.yml` / `verification-originals.yml`）の実行および成果物検証

## 5. 原資料で確認された特記事項（空欄・欠測等）

2025年分の北部消防署観測所データでは、2月のみ時間別セルの空欄（`source_blank`）が確認された。原資料の表記を恣意的に `0` や欠測へ書き換えず、`null` および `flags: source_blank` として原情報を保存している。

- `2025-02` `precipitation_mm`: 時間別セル全 `672` 件（28日×24時間）が原Excel上で空欄（`source_blank`）
- `2025-02-06` 19時・20時 `temperature_c`: `2` 件が空欄（`source_blank`）
- `2025-02-06` 19時・20時 `relative_humidity_percent`: `2` 件が空欄（`source_blank`）
- 2025年1月、3月〜12月: 時間別セルの空欄 `0` 件
- 重複日ラベル・未解釈風向表記: `0` 件

## 6. 既存設計に関する改善課題（別案件として切り分け）

2025年分の採録には直接影響しないため改修を見送ったが、2024年以前の遡及採録や他観測所展開の前に検討すべき設計課題として以下を記録する。

1. **`KNOWN_DUPLICATE_DAY_EXCEPTIONS` の観測所IDによる適用範囲限定**
   - `scripts/import_other_station_year.py` および `scripts/verify_other_station_year.py` の例外テーブルが観測所IDでスコープされておらず、他観測所の同一年・同月に誤適用されるリスクがある。
2. **`location_periods` / `location_period_id` と共通処理の整合**
   - `docs/data-model.md` §7.2 で定義された所在地履歴管理は文書上のみであり、共通スクリプト側では参照・検証されていない。
3. **2014年8月27日装置更新に関する観測所固有処理の一般化**
   - `scripts/verify_other_station_year.py` の2014年装置更新チェックが `station_id == "juo-community-center" and year == 2014` にハードコードされており、同様に2014年8月27日更新注記を持つ北部消防署等の2014年遡及採録前に一般化が必要。

## 7. 未確認事項・疑義・保留事項

- **2026年2月17日の移転・改称（北部消防署 → 南静公園・日高観測所）の系列継続性**
  - 公式一次資料（`https://tenki.city.hitachi.lg.jp/area/hokubu`・令和7年度日立市予算の概要PDF等）により移転・改称の事実は確認済みだが、2026年以降の年別観測資料が未公開のため、同一観測系列として扱われるかは未確認である。
  - `metadata/stations/hokubu.yaml` および `metadata/collection-status.yaml` では `continuity_status: unverified_pending_2026_annual_publication` として管理し、移転前後を推測で連結しない方針とした。
- **2024年以前の遡及採録**: 今回の試行受入完了後に改めて承認・着手する。
- **2007年以前の一括アーカイブ（`sonota1.htm`）**: 未検証。

## 8. 独立検収指摘（AUD-HOKUBU-01〜04）への対応記録

2026-12-27 の独立検収報告（さやか）で指摘された4件について、採録済みデータ本体（`data/hokubu/2025/*`・`docs/data/hokubu/*`・`metadata/*`・月別検証報告）のSHA-256を一切変更せず、以下の通り修正・証跡補完を実施した。

- **AUD-HOKUBU-01（HTTPレスポンス完全性保証の厳格化）**
  - `scripts/other_station_safety.py` にて、最終応答を HTTP `200 OK` に限定（`206 Partial Content` 等の非200応答を拒否）、`Content-Range` ヘッダを拒否、`Transfer-Encoding` と `Content-Length` の併存や複合/未対応 `Transfer-Encoding`（例: `gzip, chunked`）を拒否し、単一 `chunked` 宣言時も `http.client.HTTPResponse.chunked is True` の整合を検証するよう修正（コミット `39adf78`）。
  - `tests/test_other_station_safety.py` に、メモリ上の生HTTPレスポンスを標準 `http.client.HTTPResponse` で解析する実フレーミング回帰テストを追加。
- **AUD-HOKUBU-02（証跡パッケージと対象コミットの一致保証）**
  - `scripts/package_audit_evidence.py` を修正し、`changed-files.zip`・`SHA256SUMS.txt`・`repo-evidence/*`・集約Markdown内のリポジトリ由来文書をすべて作業ツリーではなく対象確定コミット（`head_sha`）のGitオブジェクト（`git cat-file`）から直接生成するよう変更。作業ツリーがdirtyな状態の実行をデフォルトで拒否し、コミット由来証跡と明示指定されたローカル実行補助ログを明確に分離した（コミット `7ee4108`）。
- **AUD-HOKUBU-03（全コミット差分・Gitモード・禁止ファイル・ログ機密点検）**
  - `base..head` の最終差分だけでなく、範囲内の全コミット差分を `git diff-tree -z`（NUL区切り）で全件走査し、追加・削除・改名の両側パスおよびGitモード（通常ファイル `100644`/`100755` および削除 `000000` のみ許可。シンボリックリンク `120000` 等は拒否）を検査するよう修正。ローカルログは `--log` による明示指定のみとし、機密情報パターンの自動点検を追加した（コミット `7ee4108`）。
- **AUD-HOKUBU-04（原Excelサイズ報告不一致の原因確認とヘッダ生ログ補完）**
  - 事前調査メモに記載した湿度 `370,176 B`・降水量 `246,784 B` は、実ファイル（湿度 `370,688 B`／Apache `ETag: "5a800-..."`、降水量 `246,272 B`／Apache `ETag: "3c200-..."`）に対してちょうど512Bずれた**事前報告時の転記誤り**であったことを確認した。
  - `curl`（`--proto =https --proto-redir =https --max-filesize 67108864`）による再照合を実施し、全5件について公式HTTPSの最終URL一致（リダイレクト0回）・HTTP 200・`Content-Range` 不在・`Content-Length`＝実バイト数＝`ETag` 16進サイズ・64 MiB上限内・マニフェスト記載SHA-256との完全一致・生HTTPレスポンスヘッダを `10_aud_hokubu_04_http_headers_and_sha256.log` に記録し、監査証跡パッケージへ同梱した。
