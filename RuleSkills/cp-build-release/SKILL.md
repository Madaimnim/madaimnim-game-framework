---
name: cp-build-release
description: 瘋玩（CrazyPlay）共用技能：遊戲打包、APK、EXE、H5、進版、簽章、成品交付與留存；不新增發布授權。
metadata:
  category: "瘋玩"
---

# 瘋玩｜打包交付
依當前專案 AGENTS 及作品專用規則，使用本案 Tools/RulesSkills.py 或 shared-rules.json 指定共用根的 RulesSkills.py，帶 --project-root <實際專案根>。打包依第 0 節執行 read build-release --target exe|android|h5 --channel none|erolabs|mugua|youdianse|funplay（各選一，批量可重複指定，未知渠道用 all）。無平台用 none。單查版本或清理用 --heading 指定適用小節。目標不明讀完整模組，部署、回源及快取另依對照補讀。僅明確啟用者按需讀取，其他專案或校驗失敗時讀完整規範。依第 0 節補讀跨域條款，同版已讀不重載。技能不增加操作或發布授權。

打包前依第 5 節與 cp-localization-audit 執行作品正式文字及字型檢查，未通過先停。
