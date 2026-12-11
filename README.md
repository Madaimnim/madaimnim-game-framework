# 共用規範唯一入口

正式維護來源為本GitHub儲存庫；各環境只保留一份COMMON_RULES.md正文。先讀AGENTS.md的維護／發布流程，通用條文見COMMON_RULES.md，不在遊戲專案維護副本。

## 開始工作

每個新工作對話從專案根執行 `python Tools/UpdateRules.py`。更新器比對GitHub正式Release與SHA256SUMS，本機落後才下載至共用位置，相同不重寫；依輸出路徑完整閱讀正文。僅查位置用 `--show-location`，不代表已驗證遠端最新。來源衝突或網路失敗保留內容並報錯，不能假稱已同步。

## 本機位置與換機

機器專用位置記在CODEX_HOME/shared-rules.json：`{"root":"<本機共用目錄的絕對路徑>"}`，不提交私人設定。未配置的新環境預設使用CODEX_HOME/shared-rules（CODEX_HOME未指定時為使用者家目錄/.codex）；工具會從已校驗的Release初始化必要檔案。換機需要Python3.8以上及GitHub連線，讀取前實際驗證，不能假定另一台電腦已安裝。

各專案COMMON_RULES.md僅為短指標，AGENTS.md及更新工具保持可攜；PROJECT_RULES.md只保存本案識別、資料／場景／工具入口、特有契約、例外與待辦。個人風格庫僅由COMMON_RULES第9節提供按需參考入口；一般規範同步不下載、不派送到遊戲專案，明確需要時才取用所需風格。

## 修改與發布

使用者要求維護通用規範時，依AGENTS.md核對遠端及本機修改，合併、測試、升RulesVersion與風格manifest版本、提交／推送；主分支workflow發布不可覆寫的rules-版本。回讀Release對應提交、內容及雜湊後才稱完成。正常工作檢查更新不自動提交遊戲或無關檔案。共用規範維護已獲授權的內容不能只停留本機。

## 舊專案轉為短入口

從共用維護目錄執行 `python UpdateRules.py --workspace-root <工作區> --sync-updater` 預覽，再加 `--apply`。依已登記授權處理；一致或已校驗基線才替換舊正文，先更新工具再寫指標。未知／修改／同版衝突保留，不用強制覆寫；手動比對後可給限定雜湊的--reviewed-baselines。回讀每個入口解析到同一正文，不搬資產、不提交遊戲Git。

## 測試

`python -m unittest discover -s tests -v`

保留既有下載／降版／本機修改與風格校驗回歸，另驗證唯一正文、初次初始化、指標遷移預覽／衝突／重複執行與私人位置配置。

## 索引

通用規範涵蓋權限、資料歸屬與舊美術日期留存、美術生成／圖片None、九宮格與圖片／影片比例驗收、Unity/UI結構（最少必要Canvas／容器、用途命名與引用清理）、文字唯一來源、內容版本／淺層Builds、證據與成果文件。個人風格索引在ArtStyles/manifest.json；跨專案角色只保存已授權最小定位，不發布私人原圖或設定。登記工作區與本機映射只記本機Git私有狀態。


## 正文閱讀入口

先讀[COMMON_RULES.md 第0節](COMMON_RULES.md#0-每次先讀優先事項)的優先事項與任務對照，再讀適用章節；AGENTS要求全文時按章分段補讀，不把截斷輸出當已讀。建置任務先讀第7節「打包與進版確認」，其餘細則只在對應章節維護，不另存速查規範副本。

九類章節編號保持不變，方便既有專案引用。章節卡／故事線修改另須先讀第3節工具契約及本案正式工具說明；場景作者增量與舊Prefab整頁生成不得混用。規範整理歷史由Git／Release回查，不在入口累積各版摘要。

建置出口另依COMMON_RULES第7節執行完整包集中、測試最新一輪留存及可回復交接；AIWorkspace保存紀錄，完整遊戲包由指定Build根管理。規範發布與各專案工具接入分開驗證。

## 共用資料庫

統一導覽及獲取規則只維護於 [COMMON_RULES.md 第9節](COMMON_RULES.md#9-已登記的跨專案共用資源)。說「共用資料庫」先讀該節，分別前往美術、音樂音效、Unity特效及The Far Veil角色基準；本機素材收藏不取代正式入口。

美術條目仍在ArtStyles，音樂音效條目在MusicAudio；外部Unity與角色專案保留各自唯一來源。這裡不另抄一份總表或具體條目。

## 按需 Skill 試行

只有明確啟用的專案使用同版 RulesSkills.py 與 RuleSkills/manifest.json；其他專案仍全文閱讀。共同正文完整保留，技能僅按需擷取既有章節，不維護另一份規範。

啟用專案的新對話先照常 UpdateRules.py，再執行 Tools/RulesSkills.py sync、core、project-core；依任務使用 read <module> 或 project-read <heading>。list 只列已安裝規範技能，完整可用技能以本次對話清單為準；列清單不讀全部正文。版本／雜湊不符或工具不可用時退回全文。

RuleSkills.zip 與 RulesSkills.py 由同一不可變Release及SHA256SUMS校驗，sync保護未知／本機修改，僅更新已明確啟用專案的受管理技能檔。rollback預設預覽，--apply只回復已登記入口與技能；遇管理區塊或技能被另改時停止，保護無關筆記、遊戲程式、資產、成品與雲端。舊Release保留，既有對話已讀上下文不能回收，需新對話驗證。

## 瘋玩自訂技能共用安裝

10 個 cp-* 技能以「瘋玩｜用途」顯示，維持任務語意自動選擇。使用者層安裝讓同機不同專案可發現同一來源；不自動啟用其他專案按需閱讀，也不新增遊戲操作授權。

先校驗同版 Release 的 UserRuleSkills.py、RulesSkills.py、RulesSkills.zip 及正文，再執行 `python UserRuleSkills.py sync` 預覽，加 `--apply` 安裝。預設 CODEX_HOME/skills（CODEX_HOME 未設定用 ~/.codex），保護未知／修改的同名檔；`rollback` 預覽，加 `--apply` 還原本工具所管理的檔案。私有安裝狀態留 CODEX_HOME，不進公開來源。顯示分類不宣稱介面支援資料夾；技能清單以每個對話實際可用項目為準。

快取、Manifest更新及HLS預熱依COMMON_RULES第7節「網頁與串流快取、更新及預熱」；cp-fmv-playback與cp-build-release讀同一節，技能只維護發現與路由。

平台 SDK 登入／切帳／購買續接、渠道建置差異，以及 H5 真實開始手勢／聲音／行動瀏覽器畫面，統一見 COMMON_RULES 第7節對應小節；build-release 讀取整節，fmv-playback 同時路由聲音／畫面及驗收矩陣。規範發布與各作品實際接入分開記錄。

跨專案設定／SDK／建置來源查找依 COMMON_RULES 第1節「跨專案設定與來源查找」；盤點與本機映射留私人位置，不隨公開 Release 派送。
