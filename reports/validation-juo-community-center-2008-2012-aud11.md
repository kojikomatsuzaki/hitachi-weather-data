# AUD-11-01〜03 修正後の再検証報告

- 実施日：2026-12-27
- 修正前PR #11 head：`47db4c00c4a969edc60ff276272786f58f0305ac`
- 実施：さやか（構築担当）。独立静的再検収・証跡監査・オーナー受入待ち。

## 原資料・照合結果

| 年 | 原Excel SHA-256（降水量） | 照合件数 | 不一致 |
|---|---|---:|---:|
| 2012 | `d00df1df5ccce5d4c20c496594335e7c10f9342152247fc60a78661ab0841436` | 23,959 | 0 |
| 2011 | `a3dafee9b61fd5bc28e0a58330f0dffb39d4790aea1d6aa9bb34929e76cfb571` | 23,897 | 0 |
| 2010 | `f2ebab50127c7e2ce438cbd3cfcc9b46914aec92cc3217351e07d5f863ca88f8` | 24,037 | 0 |
| 2009 | `c48d7c6028bd6fa70151ab7d226bbd936f6c6345e059e5a4c5744f3a741458a1` | 23,897 | 0 |
| 2008 | `f9eab68f0ecbb79e480dbf6a3cb4cfa3d5f175e495395553e750508bf9e478cd` | 27,097 | 0 |
| 合計 | 5ファイル一致 | 122,887 | 0 |

`python -m unittest discover -s tests -v`：67件合格（追加8件、失敗・エラー・スキップ0）。

追加テスト：
- 正常な疑義記録
- 出典SHA不一致
- 疑義欠落
- 疑義重複
- 月正本からの疑義欠落
- 理由・日時の異常形式
- 月正本との理由不一致
- 原セル不一致

## 2008年の原表記・観測履歴

1・2・8月の時刻別欄はそれぞれ744・696・744セル、日合計欄は31・29・31セルがすべてX。月合計0.0は原資料のまま保持。ハイフン・空欄とは区別する。

| シート | セル | 記載日時欄 | 原文字列 |
|---|---|---|---|
| ３月 | C24 | 2008-03-21 2時欄 | 3月21日から観測開始 |
| ７月 | C32 | 2008-07-29 2時欄 | 通信系統の不調により、観測停止 |
| ９月 | Q12 | 2008-09-09 16時欄 | 9月9日15時に復旧 |

観測所メタデータの3記録について、原ExcelのSHA・シート・セル・原文・時刻欄を直接照合した。観測時刻欄を開始・停止時刻と解釈しない。

## 観測値不変・派生整合

該当の正本3件・派生3件の修正前後を再読込し、notesだけを除いた全フィールドの一致を確認。全65対のYAML・JSONも意味上完全一致。

| 対象 | 修正前／後 SHA-256（注記のみ変更） |
|---|---|
| `data/juo-community-center/2008/01.yaml` | `b988dea5806ff690e72cd5dfa2058ea51ccfdce7f6215666711103bd38e0dbf5` → `8a0196b9da65d2872fc76428195373632c4707fe5c70ee5f426e67a995e6c6ec` |
| `docs/data/juo-community-center/2008/01.json` | `e0f9183082f0c64046079cb5b58b8c228061143c543d55d5b149ab2c4b3936e7` → `e9af96b959ff55d10a8e104e8e7302dddeb336e55c764d05e834a33919e35f28` |
| `data/juo-community-center/2008/02.yaml` | `4ef065be0af346d182bc97febd9aeae4a26cf7b9d070b0e3396afeb87454e920` → `efe794a3fe0a106e34d0b5eee04d60d1631485ae269f90c9f2f6a7bec17ec656` |
| `docs/data/juo-community-center/2008/02.json` | `89e2517513bf36d450373c2f5aaea04aac7dfdae38e703198064d0bce5889e24` → `c0ae7ebaf7f2d907f15a6a00f0dd2ebb05b4a08765ad50c6b1482c81493445c8` |
| `data/juo-community-center/2008/08.yaml` | `860658a4dd235fb64dd9029f68bc9400072a3767e3de465371e6381d4fc83d78` → `c786001b2ce8cad6d74cdf4042edb792ab2a45fa269215893b0af84e763716dd` |
| `docs/data/juo-community-center/2008/08.json` | `6458606a3ce7f7fa913f0d2b9d67291b20a7bca8073e5ee468f97c668efb3fb7` → `61828dfe4a36a43fa55773307cd54168df15ed0e577fa09aa0390cda54b7e579` |

## 回帰確認

| 年 | 照合件数 | 不一致 |
|---|---:|---:|
| 2013 | 24,063 | 0 |
| 2014 | 134,405 | 0 |
| 2025 | 130,278 | 0 |
| 合計 | 288,746 | 0 |

3年の正本・派生78件をGitHubの修正前PR headのblob SHAと照合し全件一致。
2025年2月および年次集計には従来の生成器でも再生成時に注記の追加・キー順序の差が出ることを、修正前コードの再実行で確認した。修正前後の生成器による結果は同一。観測値・集計値は一致し、今回のコミットには既受入データを含めない。既存の生成差分は別途改善候補。

疑義台帳・横断照合報告・出典マニフェストの既存ファイルはSHA-256不変。

## 再現手順

原資料をbuild/内に配置し出典SHA-256を照合する。
`python scripts/import_other_station_year.py --station juo-community-center --year 2008 --source-directory build/2008`
および `python scripts/generate_web_data.py --station juo-community-center --year 2008`。
各対象年は `python scripts/verify_other_station_year.py --station juo-community-center --year YYYY --source-directory build/YYYY`。
テストは `python -m unittest discover -s tests -v`。

この報告は実行者による検証証跡であり、独立検収または独立証跡監査を代替しない。
