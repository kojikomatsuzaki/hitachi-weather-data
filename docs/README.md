# Web公開ディレクトリ

このディレクトリは GitHub Pages で配信する閲覧用ファイルです。正本はリポジトリ直下の `data/` にある YAML で、`data/` 以下の JSON は公開用の派生物です。

- `index.html`：正式公開の観測値閲覧画面
- `app.js`：観測所・年月日・記録時刻の選択、観測値とグラフの表示
- `site-shell.js`：正式ページとプレビューで共通利用するヘッダー・フッター、ナビゲーションの生成
- `site-shell.css`：共通ヘッダー・フッターのスタイル
- `style.css`：画面のスタイル
- `data/stations.json`：観測所メタデータと各観測所の公開indexから生成する観測所一覧
- `data/index.json`：日立市役所の公開対象年月一覧
- `data/<station_id>/index.json`：その他の観測所の公開対象年月・年次集計一覧
- `data/<station_id>/YYYY/*.json`：その他の観測所の派生JSON（年次集計は来歴欄から参照）
- `data/YYYY/MM.json`：正本YAMLから生成した観測値
- `preview/index.html`：日立市役所観測所専用の独立した操作確認用画面（共通ヘッダー・フッターのみ共有）

原資料の空欄、観測予定なし、未提供の観測要素、数値0は混同しません。記録時刻はその日の観測レコードに基づきます。データの出典と検証についてはルートのREADMEと採録方針を参照してください。

更新時は生成処理と表示を検証し、最後に実際のディレクトリ内容を確認してこのREADMEを更新します。

## トップページの収録表

`README.md` と `docs/index.html` の coverage マーカー内は同じ正本から生成する。収録年は受入済みの正本月ファイルと収録状況メタデータ、観測所名・観測要素はそれぞれのメタデータ、保留理由は採録保留記録から取得する。市役所は全12か月が存在する正本年を使用し、その他6観測所は `collected_years` に登録された年だけ表示する。対象年が変更された場合はマーカー内を直接編集せず、次を実行する。

```sh
python scripts/generate_station_coverage.py
python scripts/generate_station_coverage.py --check
```

収録年・観測要素の一覧は表示用の派生情報であり、観測値の存在を保証しない。年の欠けを連続年の表記で隠さない。従来の観測値・日別グラフ・公開JSON・URLは変更しない。

## 原資料の表示書式

`data/source-display-formats/` は `metadata/source-formats/` の受入済み書式目録から生成する専用sidecarであり、観測値JSONとは別である。検証済み6観測所99観測所年の固定小数点書式のみ表示へ適用する。市役所の表示対応付け、標準・複雑書式、日別・年次集計は未対応。原値とグラフ座標は変更しない。

`python scripts/audit_source_formats.py --generate-web` で再生成し、正式CIで正本ハッシュと生成物の完全一致を確認する。
