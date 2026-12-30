---
development_standards:
  repository: https://github.com/kojikomatsuzaki/development-standards
  version: "2.0.0"
  adopted_revision: "8fef7f48b2728c21252cfd18aeadfa5167afb684"
  approved_body_revision: "2ad9ca868bec79124c5f745e15b9d16589e35c5f"
  approval_record: https://github.com/kojikomatsuzaki/development-standards/pull/6
  adopted_on: "2026-12-30"
  adopted_by: 小松崎浩司
  adoption_source: conversation
  retroactive_application: false
---

# 日立市天気相談所観測データアーカイブの開発規約

## 共通規約

[development-standards 2.0.0 Approved（固定参照）](https://github.com/kojikomatsuzaki/development-standards/blob/8fef7f48b2728c21252cfd18aeadfa5167afb684/AGENTS.md)
を採用します。上流のmainやlatestへ自動追従せず、変更には小松崎浩司の承認を得ます。
2026-12-30の会話で、オーナーは「2.0.0の正式承認後に採用する」と選択し、その本文SHAを明示した確認に「この本文を正式承認する」と回答しました。
これはAIによる会話からの転記であり、本人がGitHubのレビューを行ったという意味ではありません。

## このプロジェクト固有の規則

- 作業前に [README](README.md)、[採録方針](docs/collection-policy.md)、[データモデル](docs/data-model.md)、[実行安全性](docs/execution-safety.md)、[検証方針](docs/ci-verification.md) を読む。
- 正本観測値・出典のYAML、原資料の書式メタデータ、公開JSONやWeb表示を区別する。原資料の値を表示桁数で丸め直さない。
- 原ExcelのURL・SHA-256を照合し、第三者資料の再配布条件が未確認の間は原Excelをコミットしない。
- 提供対象外、原資料の空欄、欠測、判読不能を混同しない。疑義は台帳に追記し、推測で既受入値を変更しない。
- 新規採録・訂正には独立検収、証跡確認、オーナー受入を適用する。正式CIとローカル試験は区別する。
- 既受入ファイルの無断一括整形・再生成を避け、変更前後の差分と対象を明示する。古い帳票の再生成コードは再現性と互換性を保持する。
- 歴史資料の原日付と1〜24時の原時刻表記は維持する。観測時刻と集計区間の意味が未確認ならISO時刻への変換を断定しない。観測所タイムゾーンはメタデータで管理する。
- CSSは既存の共通シェル用と観測表示用の責務分離を維持し、必要性なく追加分割しない。
- ライセンスは小松崎浩司の判断を待つ。メール送信・決済はその回の明示承認が必要。

## 段階的な適合性改善

[現状評価](reports/development-standards-assessment-2026-12-30.md)を起点に改善します。
採用は過去の成果に遡及適用せず、採録済み資料の受入を取り消しません。
未完了の書式調査、YAML検証、収録状況の生成、旧帳票処理の整理等は個別の検証とレビューで進めます。
