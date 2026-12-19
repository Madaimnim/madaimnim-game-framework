# 共用規範唯一入口

本儲存庫維護通用規範及同步工具。條款唯一來源為 [COMMON_RULES.md](COMMON_RULES.md)，規範維護／發布流程唯一來源為 [AGENTS.md](AGENTS.md)；本頁只提供入口，不另列一套規則或歷史摘要。

## 開始工作與閱讀順序

1. 從實際專案根依該案 AGENTS 執行 `python Tools/UpdateRules.py`，核對 Release 版本、SHA-256 及輸出的唯一本機正文位置。`--show-location` 只查位置，不代表已校驗最新。
2. 讀 [第0節任務與閱讀對照](COMMON_RULES.md#0-每次先讀優先事項)、第1節及本案規則。明確啟用按需且同版校驗通過者，讀核心／本案必要限制與索引，再依任務取用適用條款；其他情況依專案入口讀全文，截斷須分段補讀。
3. 修改前依第0節補讀適用正文，交付前依第6節及專項條文驗證。同版本已讀且未變內容不重讀；範圍擴大再補讀。不以索引代替適用正文。

## 查找入口

| 要查什麼 | 唯一指引 |
|---|---|
| 各作品 SDK、設定、打包入口、影片來源及已知問題 | 第1節「跨專案設定與來源查找」；私人盤點定位後，回正式專案來源核對。 |
| ECS 維護、上傳、發布或 Workbench 連不上 | [第1節「伺服器維護與 Workbench 故障速查」](COMMON_RULES.md#伺服器維護與-workbench-故障速查) |
| 打包、渠道、版本、簽章與成品留存 | 第0節「第7節閱讀對照」→ 第7節適用小節。 |
| 播放、CDN／OSS／HLS、回源共用與快取 | 第6節證據定位、第7節快取及回源小節；沿影片技能同版路由。 |
| 共用美術、音樂音效、Unity特效 | 第9節總表及對應唯一來源；不整包派送素材。角色參考依所屬作品入口。 |
| 修改、測試、提交與發布通用規範 | AGENTS.md；規範發布不代替遊戲實作或驗收。 |

## 本機位置與換機

`CODEX_HOME/shared-rules.json` 的 `root` 指定本機共用根；未配置時沿更新器預設的 CODEX_HOME/shared-rules，CODEX_HOME 未設定則使用者家目錄/.codex。私人盤點的 `projectInventory` 映射依正文第1節配置，不提交本機路徑或盤點內容。

各專案 COMMON_RULES.md 只作短指標，PROJECT_RULES.md 保存本案識別、正式入口與必要例外。新機／雲端須另行配置權限及私人來源；公開 Release 同步不代表這些資料已可讀。

## 按需讀取與技能安裝

已啟用並校驗後，無平台 Windows 打包可用 python RulesSkills.py --central-root . read build-release --target exe --channel none。跨域補讀依正文第 0 節。

- 作品明示啟用時，僅查入口用 RulesSkills.py --project-root <Unity根> lookup pause|settings --expect <作品>，預設顯示第一頁。用 --page N 讀完。未配置專題時包含完整作品規則。
- 查占用用 RulesSkills.py --project-root <Unity根> inventory --expect <任務代號> [--area temporary|library|localization] [--group 子目錄] [--top 10]。限已登記 H5 來源的作品。top 另列連結與巢狀工程，非全部受保護時另列受保護項。core、read、project-core、project-read 可加 --page 1 起逐頁讀完。長文未分頁時提示總頁數，分頁輸出首尾含相同頁碼及內容識別碼。已受管的單一技能可用 UserRuleSkills.py sync --only cp-files 預覽再加 --apply，維持其他技能與整批版本基線。
- 已啟用專案依本案入口定位同版 `RulesSkills.py`；校驗正文及技能 manifest 後讀 `core`，再以 `read <module>`／`--heading` 取適用條款。`project-core`／`project-read` 僅用於已配置的專案必要限制與章節。不能假定每案都有 Tools/RulesSkills.py；缺件／混版沿正文要求退回全文。
- 使用者層 cp-* 技能的發現與專案按需啟用是兩件事。已獲安裝授權時，從同版 Release 校驗 `UserRuleSkills.py`、`RulesSkills.py`、`RulesSkills.zip` 及正文，執行 `python UserRuleSkills.py sync` 預覽，加 `--apply` 套用；`rollback` 同樣先預覽。保護未知／被修改檔，不改內建技能或自動啟用其他專案。
- 技能只路由唯一正文，不存條款副本，不新增遊戲、UI 或發布權限。實際可用技能以本次對話清單為準；其他電腦與既有對話須另驗證。

## 維護、同步與測試

規範維護的授權範圍、升版、測試、提交／推送、Release、回讀與登記工作區同步，完整依 AGENTS.md；未知基線或並行修改不強制覆寫。

舊入口同步沿既有更新器：`python UpdateRules.py --workspace-root <工作區> --sync-updater` 先預覽，加 `--apply` 套用；不是一般讀取的必要動作。指定基線覆核、失敗保護與回報仍依 AGENTS.md，不自行搬素材或提交遊戲 Git。

回歸命令：`python -m unittest discover -s tests -v`。正文維持第0節及第1–9節的編號與既有小節名稱；調整位置或路由時，驗證按需讀取不漏條款，歷史由 Git／Release 回查。

技能盤點用同版 RulesSkills.py list。skills 列發行來源，localExtensions 只列本機額外的 cp-* 名稱，不讀內容、不代管私人檔案。既有專案改為代號前綴規則檔時，先核對所有複製、驗證及復原工具；同時存在新舊規則檔時 project-core 拒絕選用。

## 私人來源與還原

本機以 `python -B BuildRuleSkills.py --package` 驗證全部附件，無網路寫入。完整版本演練從中央工具目錄執行 `python -B UpdateRules.py --runtime-root <獨立空目錄> --runtime update`。只在明確接入後使用，絕不可指定現用 Git、作品或安裝目錄。
每次工作固定使用輸出的版本目錄。改用 `offline` 唯讀核對當前版本，`rollback` 回到已驗證的上一版並暫停升級，經確認才用 `resume` 解除暫停。兩版已占用時先檢查使用者及還原點，不自動移除舊版。這些操作不會改動 Codex 或 Claude 的 Skill 安裝。

隔離驗收用 `python -B UserRuleSkills.py trial --target codex --from-version <前一版> --vault <私人庫> --commit <已審閱完整提交>`，Claude 用 `--target claude`。從 GitHub 登入下載兩版到記憶體，只在自動回收的空目錄做預覽、更新、重跑和逐檔還原。此試驗不代表正式客戶端已載入。

- 已登入 GitHub CLI 時，執行 `python UpdateRules.py --authenticated --verify-only` 唯讀比較最新 Release 與中央正文。去掉 `--verify-only` 才同步。校驗失敗保留本機內容，查位置不算校驗。
- 從已發行的同版工具目錄，執行 `python UserRuleSkills.py --codex-home <目錄> sync --authenticated --vault <私人庫> --commit <已審閱完整提交>` 預覽。Claude 改用 `--claude-home`。底版、來源或本機修改不符即停。還原用同一目標的 `rollback`，只回前一次變更。預覽確認後加 `--apply`。未發行工具不應寫入正式安裝。
- `python RulesSkills.py --project-root <作品根> doctor --vault <私人庫>` 查本機容量、路由與安裝差異。超量列複審，缺必要章節須修復。字數與分頁完整性不能證明 AI 已遵守條款。

## 新電腦安裝與日常更新

Python 3.10 以上、Git。先確認 CODEX_HOME（預設家目錄下 .codex）。新機將本庫正式 main 複製到該目錄的 shared-rules，或讓 shared-rules.json 的 root 指向既有正式 checkout 絕對路徑。不要覆蓋已有設定。從該 checkout 執行以下命令，更新前確認工作樹乾淨、最新正式 Release 已對應此提交。

    git pull --ff-only
    python -X utf8 UserRuleSkills.py sync
    python -X utf8 UserRuleSkills.py sync --apply
    python -X utf8 RulesSkills.py list

預覽不寫入，套用只管理發行清單。相同版本可重跑。遇同名未納管或手動修改的檔案先保留比對，不能強制覆蓋。首次合併已逐檔審閱的本機擴充時，可在 sync 預覽和套用各加 --adopt-json <本機清單>，JSON 只列已審閱且尚未受管的技能相對檔名（如 cp-cloud-ops/SKILL.md）與 SHA-256，內容變更即停止。此清單不公開，後續正常更新不帶此參數。還原用 UserRuleSkills.py rollback 預覽再加 --apply。新對話核對實際可用清單。各案仍依 AGENTS 校驗共用正文；有獨立試行工具時依其入口 sync。

私人資料不在發行包。經授權者在 CODEX_HOME/crazyplay-private.json 設定 cloudHandbook、databaseRules 對應的本機檔案絕對路徑。不要放金鑰或提交此檔。未獲權限仍可使用其他技能。文字盤點的 scripts/audit.py 隨包驗證、安裝和還原。
