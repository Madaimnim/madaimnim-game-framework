# 共用規範維護入口

## 範圍與唯一來源

- 此儲存庫維護跨專案規範及同步工具，不保存遊戲帳密、內部成果文件、裝置識別或原始問題證據。
- 開始先完整閱讀本檔、COMMON_RULES.md、README.md 與本次修改檔案，核對 Git remote、主分支、工作樹及遠端最新提交。
- 正式維護來源為 GitHub 主分支；本機 checkout 保留工作中修改；Release 提供唯一共用正文的下載來源。不得把未納入此儲存庫的資料夾宣稱已推送。

## 授權界線

- 使用者明確要求更新、完善或維護共用規範，且未限定討論、草稿或本機時，完成該次相關檔案的比對、修改、測試、提交、推送、Release 發布、下載回讀驗證及目前專案入口核對，不逐步重問同一授權。
- 一般專案工作、讀規範或下載同步不授權上傳。發布不包含其他專案程式、無關修改、強制推送、忽略檢查、覆蓋他人變更或修改帳號安全設定。
- 若有無關未提交修改，只處理本次檔案；涉及同檔衝突而無法安全合併時保留現場並提出具體問題。

## 上傳與發布

1. fetch 遠端並比對主分支、工作樹及 Release。保留本機既有條文與遠端更新，不能直接用其中一份整包覆蓋另一份；新版本必須高於已知本機與已發布版，禁止同版換內容或降版。
2. 修改原維護檔，不另建規範副本。COMMON_RULES.md 放各專案通用工作原則與成果描述方法；本檔放維護、衝突與發布流程；UpdateRules.py 放下載工具；README.md 只維護使用入口。
3. 依改動執行工具測試、版本／來源格式檢查及公開內容檢查；只 stage 本次相關檔案。提交後再核對遠端是否前進，使用正常 fast-forward 推送；拒絕 non-fast-forward 時重新比對，不使用 force。
4. 主分支更新會由 .github/workflows/publish-rules.yml 測試並發布 rules-<RulesVersion>。Release 必須對應本次提交，包含 COMMON_RULES.md、UpdateRules.py、AGENTS.md 與 SHA256SUMS.txt。已存在版本不覆寫，必須另升版。
5. 等待 workflow 結束並確認結果；失敗時保存診斷、做最小修正，再以新版本重試，不跳過測試宣稱發布完成。
6. 從專案使用的 releases/latest/download 實際下載並比對版本、SHA-256、檔案內容及 Release 對應提交。只有主分支成功或 workflow 排隊，都不能稱為發布完成。

## 下載、唯一正文與專案入口

- 各專案保留短指標，不保留全文；依自己的 AGENTS.md 在新對話開始執行一次 Tools/UpdateRules.py；遠端失敗保留唯一本機正文並明示未驗證最新，不阻塞無關工作。
- 工具預設只更新唯一共用COMMON_RULES.md及本機同步基線；個人風格庫只依COMMON_RULES入口於需要時明確取用；不自動覆蓋專案 AGENTS.md／PROJECT_RULES.md，不修改遊戲或自行提交。
- 使用本文對應版本的 UpdateRules.py。舊工具未提供 UpdaterVersion、降版／同版衝突及本機修改保護時，由 AI 從同一 Release 取得工具並比對 SHA256SUMS，確認符合現有入口後更新專案既有 Tools/UpdateRules.py；不額外建立第二個更新器。
- 比對內容與版本：相同內容則不重寫；遠端較舊或同版內容不同則阻擋；本機偏離已同步基線／Git HEAD 則阻擋自動覆蓋。必要時先分析及合併回共用來源並發布，再經明確的 --accept-local-replacement 更新本機副本，不能以該選項掩蓋未核對變更。
- 發布後依已登記的使用者工作區授權執行全專案同步：UpdateRules.py --workspace-root <工作區根> --sync-updater 先預覽，再加 --apply 套用；共用正文回讀版本／SHA-256，每案核對指向同一路徑，列出受阻項目。沒有全專案授權時僅同步目前專案，其他專案維持各自下次工作更新。已登記的全工作區授權不逐次重問；私人路徑只記在本機 .git/rules-workspaces.json 或相關專案 PROJECT_RULES.md。

## 完成回報

分開說明本機修改版本、GitHub 提交／推送、Release 發布與回讀、已同步專案及未同步／受阻項目。任何階段失敗都保留原內容與證據，不把部分完成稱為全部同步完成。

## 美術生成規則入口

- COMMON_RULES.md第4節「美術製作與圖片設定」與第6節「驗證、交付對照與問題證據」是美術及畫面工作的通用入口，適用跨專案的Codex美術任務，不綁任何展示或畫風。維護時同步README入口，保留專案專用設定。
- 若本次授權包含Codex全域入口，發布並回讀成功後，將目前CODEX_HOME/AGENTS.md受管理區塊改為唯一正文的讀取入口，不再內嵌美術章節全文，保留區塊外內容；未有配置的遠端／其他電腦不假定已生效。不要改寫內建生圖技能。
- 新專案的AGENTS.md須指向同一RulesSource並要求讀本節；只有專案建立／規範配置已獲授權時才接入，不藉讀規則更動無關專案。
## 個人風格庫維護

- ArtStyles 是本庫的正式風格資料來源，與 COMMON_RULES.md 一起版本化發布；不在各專案維護多份分歧風格。使用者已授權的風格與通用美術規範更新，須在該任務完成 GitHub／Release／回讀與專案同步；不等同背景檔案監看。
- 修改 ArtStyles 任一檔時更新 manifest 的雜湊與 libraryVersion，並提升 RulesVersion。公開內容不得有私人路徑、專案角色設定或未獲再散布授權的原始商業遊戲截圖。新增可發布圖片時一併定義來源、權利與校驗下載流程，不能只上傳描述就聲稱圖片已同步。
- Release 額外包含 ArtStyles_manifest.json 與 manifest 所列的 STYLE-nnn.md；SHA256SUMS 涵蓋所有下載檔。一般UpdateRules.py不下載風格資源；只有明確的--style請求才將所需風格放至唯一共用快取，保護本機改動。專案入口不保存個人風格索引／描述；具體取用入口只維護在COMMON_RULES。

## 已授權的跨專案角色定位

COMMON_RULES.md 可保存使用者明確授權公開的最少角色來源索引（別名、專案相對入口／資產路徑、查找用途與限制）。此例外僅針對定位中繼資料，不包含角色設定、原圖、遊戲成果、私人絕對路徑或自動上傳角色專案。維護定位仍完成升版、測試、發布、回讀及已登記工作區同步；換機需另外配置角色專案存取。使用者層級入口只引用本正式來源，保留本機私有映射。

## 共用資料庫分工

- COMMON_RULES第9節是四類資料庫唯一導覽與獲取規則；ArtStyles保存美術條目，MusicAudio保存音樂音效條目。新增或修改MusicAudio時同步其manifest雜湊／libraryVersion、ArtStyles的libraryVersion與RulesVersion，Release包含MusicAudio_manifest.json及索引列出的MUSIC-nnn／SFX-nnn.md並納入SHA256SUMS。
- UnityEffects與The Far Veil角色基準維持獨立原來源；導覽整理不授權上傳其未提交內容或私人素材。各庫原始資產／權限／驗收與規範文字發布分開確認。

## 按需規範 Skill 維護

COMMON_RULES仍為唯一條款來源；RulesSkills.py只讀核心／適用章節、列目錄及管理明確啟用專案的版本化技能。RuleSkills 維護發現描述、讀取路由、專項操作與明確列入校驗的唯讀工具，私有來源由機器端映射，BuildRuleSkills.py產生同版manifest及確定性ZIP，不另存分歧條文。修改時保留完整正文相容、驗證條款覆蓋／雜湊／安裝衝突／還原，再與RulesVersion、兩個資源manifest版本一起發布；Release包含RulesSkills.py與RulesSkills.zip並納入SHA256SUMS。一般同步不自動啟用其他專案。試行啟用／還原基準留該專案本機Git私有狀態，不公開私人路徑或工作內容。

瘋玩使用者層技能由 UserRuleSkills.py 預覽／明確套用／還原，同版 Release 校驗後才安裝。分類顯示與已啟用專案按需閱讀分開；遷移專案副本須檢查管理基線、保留專案工具／限制及還原能力，避免同名多份發現入口。發布包含 UserRuleSkills.py；不改內建技能或其他插件。
