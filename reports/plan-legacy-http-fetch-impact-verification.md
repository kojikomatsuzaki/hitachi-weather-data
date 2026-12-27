# 旧HTTP取得処理が既受入データに与えた影響の検証計画

- 策定日（JST）: 2026-12-28
- 策定担当: 中島ふたば
- 基準 `main` コミット: `e8a9f30162184d071836de434a3a86c5c5d70e17`
- 目的: PR #12 以前の `scripts/other_station_safety.py`（`fetch_official_bytes`）において、`HTTPResponse.read(amt)` が途中切断時に `IncompleteRead` を送出せず `Content-Length` 照合も行わなかった不具合が、既受入済みの観測データ（特に `juo-community-center` 全18年分）へ影響したかを、**既存データを一切変更せずに読み取り専用で検証**する。

## 1. 検証原則（不変条件）

1. **既受入データの不変**: `data/hitachi-city-hall/**`、`data/juo-community-center/**`、`data/hokubu/2025/**`、および既存の `metadata/sources/*.yaml` は本検証の過程で一切書き換えない。
2. **公式サーバーへの配慮**: リクエスト間隔を1秒以上空け、公式HTTPS（`https://tenki.city.hitachi.lg.jp`）のみを参照する。
3. **完全性検証済みクライアントの使用**: PR #12 および AUD-HOKUBU-01 修正後の `fetch_official_bytes`（HTTP 200限定・`Content-Range`拒否・`Content-Length`完全一致・64 MiB上限）または同等の厳密検証付きクライアントで再取得する。

## 2. 検証対象

- `metadata/sources/juo-community-center-2008.yaml` 〜 `juo-community-center-2025.yaml`（全18年分・計66ファイル）
  - 2008〜2013年: 降水量のみ（6ファイル）
  - 2014〜2025年: 5要素（60ファイル）
- 参考対照: `metadata/sources/hokubu-2025.yaml`（5ファイル。PR #12で既に `Content-Length`・`ETag`・SHA-256照合済み）

## 3. 検証手順（読み取り専用）

1. **マニフェスト棚卸し**
   - 対象マニフェストの全エントリから `(station_id, year, element, url, recorded_sha256)` を一覧抽出する。
2. **公式原Excelの読み取り専用再取得と照合**
   - 一時ディレクトリ（リポジトリ外）へ各URLを再取得し、以下4点を自動記録する：
     - (a) 最終HTTPステータスが `200 OK`、リダイレクト先が公式HTTPS、`Content-Range` 不在
     - (b) 実バイト数 == `Content-Length` == Apache `ETag` の16進サイズ <= 64 MiB
     - (c) 再取得ファイルのSHA-256とマニフェスト記載 `recorded_sha256` の一致／不一致
     - (d) `xlrd.open_workbook` によるOLE2構造の正常オープン可否
3. **不一致発生時の原因切り分け**
   - **SHA-256一致かつ(a)(b)(d)合格**: 過去採録時の途中切断はなかったと確定する。
   - **SHA-256不一致**: 直ちにマニフェストを更新せず、以下の3観点を調査し別件の調査報告として起票する。
     - (i) 既存正本YAMLの12月・最終日・年次集計シートに欠落があるか
     - (ii) 既存マニフェストの `retrieved_date` と現在の `Last-Modified` ヘッダを比較し、公式側の事後差し替えか過去取得時の破損かを切り分け
     - (iii) 現行 `verify_other_station_year.py` を再取得ファイルに対して読み取り専用で実行し、原セル照合の差分箇所を特定

## 4. 推奨実行環境と役割分担

- **実行環境**: HTTP/1.1プロキシ起因の途中切断が発生しない GitHub Actions（手動実行 `workflow_dispatch`）または独立検収環境（さやか）。
- **成果物**: 全件の `(station_id, year, element, status, bytes, content_length, etag, recorded_sha256, fetched_sha256, match)` を記録した検証ログとMarkdown報告。
- **オーナー判断**: 不一致が1件でも検出された場合のみ、既存の受入済みデータを更新するかをプロジェクトオーナー（小松崎浩司）が別途判断する。
