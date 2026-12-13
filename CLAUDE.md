# Drill (drill-tracker) — プロジェクト指示

## 概要・Obsidian入口
- **アプリ名**: Drill (青チャート等の参考書進捗・SRS復習管理PWA)
- **本番URL**: https://drill-tracker.vercel.app (2026-09-30にRenderからVercel東京リージョン `hnd1` へ移行済み。旧Render URL `drill-tracker.onrender.com` は停止中のため確認目的でも叩かないこと)
- **Obsidian概要ノート**: `C:\Users\totsu\No1\アプリ開発\Drill\00_概要_Drill.md`
- **開発ログ**: `C:\Users\totsu\No1\アプリ開発\Drill\開発ログ_Drill.md`

## 技術構成
- **バックエンド**: Python / FastAPI (`main.py`, `database.py`, Vercel Serverless Functions `vercel.json`)
- **データベース**: Turso (libSQL, 東京リージョン)
- **フロントエンド**: バニラJS + CSS (`static/index.html`, `static/app.js`, `static/style.css`, `static/service-worker.js`)
- **認証・連携**: 書き込み系APIは `DRILL_WRITE_TOKEN` (Bearer認証)、学習実績は `STUDY_TRACKER_SYNC_TOKEN` で Compass (`/api/study-logs/drill-sync`) へ自動送信。

## エンティティ × 表示画面台帳 (機能対称性チェック用、2026-12-13〜)
操作や新画面を追加する着手前に、該当エンティティが出ている全画面で対称性が保たれるか確認する(`app-design-rules` §3.5)。
- **Problem (問題)**:
  1. 今日タブ・未評価の復習行 (`renderTodayRow`)
  2. 今日タブ・今日の済み行 (`renderTodayDoneRow`)
  3. 今日タブ・過去日の履歴行 (`renderHistoryRow`)
  4. 本棚タブ・問題行 (`renderBookshelfRow`)
  5. メモタブ・評価紐づきメモカード (`renderNoteCard`, `kind === "attempt"`)
  6. 統計タブ・苦手な問題一覧 (`renderStatsWeak`)
  7. 重要な問題ドロワー (`renderStarredRow`)
- **Attempt (評価記録)**:
  - 共通の「問題詳細シート」に編集・削除・履歴一覧を集約する方針(今日・本棚・過去日・メモ・統計・★ドロワーの全入口から同一シートを開く)。
  - 評価・ミスタイプ・メモ・削除・★・もう出さないの更新は共通の反映処理を通し、開いている全タブの状態・キャッシュへ同期する。
- **StandaloneNote (独立メモ)**:
  - メモタブ (`renderNoteCard`, `kind === "standalone"`) — 編集・削除対象。

## 起動・検証・デプロイ手順
- **構文チェック**: `python -m compileall -q main.py database.py` / `node --check static/app.js` / `node --check static/service-worker.js`
- **ローカル起動**: `powershell -ExecutionPolicy Bypass -File .\start_local.ps1` (ポート8001、`.env` が本番Tursoを指すためテスト時は `TURSO_DATABASE_URL` を外し `data.db` のコピー上で実行すること)
- **デプロイ**: `main` ブランチへの `git push` で Vercel (東京 `hnd1`) に自動デプロイされる（push前に必ずとっつーの了承を取ること）。
- **完了前チェック**:
  - 機能対称性: 上のエンティティ×表示画面台帳の複数入口から同一詳細UIが開き、編集・削除が別タブへ即時反映されることを検証する。
  - ショートカット変更時は `C:\Users\totsu\No1\アプリ開発\_横断\ショートカット対応表(4アプリ共通).md` に揃える。
  - PC幅(1536 / 1280)とモバイル幅(390)の両方でレイアウト崩れがないか確認する。
