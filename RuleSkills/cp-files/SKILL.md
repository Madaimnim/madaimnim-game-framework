---
name: cp-files
description: 瘋玩（CrazyPlay）共用技能：查空間占用、歷史暫存、測試副本、快取、備份、檔案歸屬、搬移、清理及舊美術留存。
metadata:
  category: "瘋玩"
---

# 瘋玩｜檔案管理
依當前專案 AGENTS 及作品專用規則，使用本案 Tools/RulesSkills.py 或 shared-rules.json 指定共用根的 RulesSkills.py，帶 --project-root <實際專案根>。執行 read files。僅明確啟用者按需讀取，其他專案或校驗失敗時讀完整規範。依第 0 節補讀跨域條款，同版已讀不重載。技能不增加操作或發布授權。

盤點先從任務取得作品代號，核對工作區與 Git 根。用上述命令將 read files 換成 inventory --expect <作品代號>，預設查 Temporary；另查用 --area library 或 --area localization，先加 --top 10 看大項，細查加 --group 子目錄。只補查缺口，識別不符先停，禁止自動刪除。
