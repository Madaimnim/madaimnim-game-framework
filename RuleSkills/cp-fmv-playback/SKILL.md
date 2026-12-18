---
name: cp-fmv-playback
description: 瘋玩（CrazyPlay）共用技能：遊戲影片、H5/iOS 片頭、黑屏與卡頓診斷，以及m3u8、CDN／瀏覽器快取與預熱。
metadata:
  category: "瘋玩"
---

# 瘋玩｜影片播放
依當前專案 AGENTS 及作品專用規則，使用本案 Tools/RulesSkills.py 或 shared-rules.json 指定共用根的 RulesSkills.py，帶 --project-root <實際專案根>。作品入口明示的純定位任務用 lookup pause --expect <作品代號> 讀完各頁；其餘執行 read fmv-playback --page 1 起逐頁讀取。僅明確啟用者按需讀取，其他專案或校驗失敗時讀完整規範。依第 0 節補讀跨域條款，同版已讀不重載。技能不增加操作或發布授權。

使用本案真實播放器與 H5 作者來源，不套他案結論。只有 Android AVPro 任務另執行 read build-release --heading "AVPro Android 渲染與打包檢查"；診斷 iOS 不讀整套 Android 建置。
快取／Manifest／HLS預熱任務由本模組讀取第7節「網頁與串流快取、更新及預熱」；發布技能沿同一正文，不另建快取規範副本。
