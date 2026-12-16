---
name: cp-platform-database
description: 瘋玩（CrazyPlay）共用技能：平台資料庫、會員、跨站權限、帳務、遷移與還原。
metadata:
  category: 瘋玩
---

# 瘋玩｜平台資料庫

依當前專案 AGENTS 及共用第 1 節「跨專案設定與來源查找」，讀取 CODEX_HOME（預設使用者家目錄的 .codex）下 crazyplay-private.json 的 databaseRules（平台規格檔絕對路徑）。先讀「三站資料庫與權限」。追查 API 的實際資料庫連線、讀寫者、部署和還原入口。列明各站資料歸屬及不可影響範圍，做隔離測試。分開回報本機驗證、正式切換與線上回查。

缺映射時依授權私人盤點定位，無法確認須明示缺口，不猜測、不以快照代替現況。不得輸出個資、憑證或公開私人來源。技能不授予發布權限。
