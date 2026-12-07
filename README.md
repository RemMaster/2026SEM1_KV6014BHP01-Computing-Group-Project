# Eventcrew
本機活動與義工協作網站。示範身份為 Tim、Jerry、Alex、Sam。

## 1. 示範帳戶

首次啟動建立：

| 帳戶 | 身份 |
| --- | --- |
| tim@example.test | 義工 |
| jerry@example.test | 已核准主辦方 |
| alex@example.test | 職員 |
| sam@example.test | 第二位義工 |

隨機密碼保存在 instance/DEMO-ACCOUNTS.txt，網站不提供下載該檔。
這是本機明文示範憑證，只使用虛構資料。
不要使用測試程式內的測試密碼(`tests/support/client.py`)登入日常示範資料庫。
重新啟動不會重設既有帳戶；遺失憑證時不要直接刪除資料庫。

首次建立資料庫時會加入 13 場以 Bristol 為背景的虛構活動。每場都有活動簡介、安全資訊、義工班次與本機照片，照片用於示意現場情境。作者與授權見 [示範活動照片來源](static/demo-events/PHOTO-CREDITS.md)。

已有示範資料庫時，可使用 `uv run tools/attach_demo_posters.py --db instance/eventcrew.sqlite3` 預覽可補圖的舊示範活動，加上 `--apply` 後更新圖片。

## 2. 已實作功能

- 真正註冊、登入、登出；職員不能公開自行註冊。
- Argon2id 密碼雜湊、Session 更新、閒置／最長有效期、角色及擁有權檢查。
- CSRF、跨來源提交檢查、登入／寫入限流、輸出跳脫、CSP。
- 十類活動搜尋、草稿、增加班次、職員活動審批、排程發布、申請、撤回、接納、候補、拒絕。
- 出席確認、附原因撤銷、同活動去重、滾動十二個月的分類 Senior 重算。
- 職員封禁帳戶、撤銷被封禁帳戶 Session、受限制的操作紀錄。
- Contractor 註冊精簡欄位、驗證頁補充資料、私人證據上傳、指定職員核准／拒絕及重新提交。
- 首頁依「人手不足優先、再按最近日期」排列，Contractor 頁加入活動宣傳圖，狀態使用語意顏色。

## 3. 證據流程：手動測試與演示

1. 開啟網站，註冊一個新的 Contractor，例如 Robin，使用虛構 Email。
2. 登入新帳戶，建立活動草稿。尚未核准時點 Publish，預期 403。
3. 開啟 Verification，選 examples/organisation.png，填寫虛構說明，提交。
4. 預期狀態為 Pending；同一帳戶已有待審資料時不可重複提交。
5. 登出，使用 Alex 登入，開啟 Contractor approvals。
6. 下載證據，填原因並 Reject。新主辦方可查看拒絕原因，再提交另一份檔案。
7. Alex 對新的提交填原因並 Approve。
8. 新主辦方重新進入工作台，確認 Approved，發布未來班次的草稿，預期成功。
9. 用 Tim 登入後嘗試同一個 /evidence/數字/download 網址，預期 403。
10. 以 Alex 查看操作紀錄，確認提交、下載、核准／拒絕都有事件；紀錄不包含檔案內容或原始檔名。

檔案限制：單檔最多 5 MiB，PDF／PNG／JPEG，副檔名與 MIME 必須一致。
PNG／JPEG 使用 Pillow 驗證格式，最多一千萬像素。
PDF 使用 pypdf 解析，限制 1–30 頁，拒絕加密 PDF 與部分根層級主動內容。
這些檢查不是完整 PDF 淨化、沙箱或惡意程式掃描。不要使用不可信的真實文件。

目前每筆提交自動指派給第一位可用職員，未實作改派。
只有提交的主辦方與該筆指定職員可下載；其他職員也不自動擁有下載權。
檔案使用隨機儲存名稱及 SHA-256 完整性檢查，放在 instance/private/evidence/。
HTTP 下載使用附件模式，不把上傳文件當 HTML 直接顯示。

## 4. 既有業務流程演示

1. Tim 申請一個未來活動班次。
2. Jerry 在 Applicants & attendance 接納申請。
3. Jerry 確認已結束的 Harbourside Street Arts Festival 出席。
4. Tim 的 Festivals & Cultural Events 從 9 / 10 變為 10 / 10、顯示 Senior。
5. Jerry 撤銷同一出席並填原因，Tim 回到 9 / 10。
6. 最後才演示 Alex 封禁 Sam；封禁會影響後續登入，請勿先封禁演示所需帳戶。

Major 在義工註冊時授予，暫定為全域標籤。
Senior 按同類別不同活動去重，以班次結束時間判斷滾動十二個月，含上下端點。
預設示範活動日期依資料庫首次建立時間產生，並非圖片上的固定日期。
所有頁面時間以 UTC 顯示。
登入每 IP／每帳戶有 15 分鐘 8 次的限制；避免在現場反覆登入錯誤。
限流與越權等破壞性案例使用自動測試資料庫，不要針對日常展示帳戶重複測試。

## 5. 檔案分工

| 檔案 | 用途 |
| --- | --- |
| start_demo.py | 本機啟動入口 |
| server.py | HTTP、Session、角色、活動、申請與出席路由 |
| database.py | SQLite 連線、初始化、示範資料與紀錄 |
| demo_events.py | 13 場預設活動的文案、照片與班次 |
| security.py | 密碼規則、Argon2id、Token 摘要 |
| uploads.py | 表單讀取、檔案檢查與私人儲存 |
| evidence_routes.py | 證據提交、授權下載及職員審批 |
| schema.sql | 資料表、約束與追加式紀錄觸發器 |
| categories.json | 十個活動類別 |
| templates/base.html | 共用頁面框架與角色側欄 |
| templates/home.html | 公開搜尋與活動列表 |
| templates/auth.html | 註冊與登入 |
| templates/contractor.html | 主辦方活動及申請管理 |
| templates/editor.html | 新增草稿 |
| templates/event.html | 活動及班次詳情 |
| templates/volunteer.html | 申請、完成紀錄及聲譽 |
| templates/staff.html | 帳戶管理及稽核 |
| templates/evidence.html | 證據提交與指定職員審批 |
| templates/macros.html | 共用表單與班次欄位 |
| templates/error.html | 錯誤頁面 |
| templates/guide.html | 英文操作說明 |
| static/styles.css | 灰白版面、側欄與表格樣式 |
| tests/ | 四層自動測試套件(unit / integration / system / acceptance)|
| TEST-PLAN-zh.md | 測試計畫與測試說明 |
| TEST-CASES-zh.md | 逐案測試說明(208 方法)|
| requirements.txt | 第三方依賴 |
| examples/organisation.png | 虛構上傳樣本 |
| TEST-RESULTS.json | 交付測試結果 |
| .gitignore | 排除環境、私有資料與憑證 |

## 6. 尚未完成

- 附證據的事件報告、完整職員報告工作流。
- 高風險活動標記、招募暫停、活動取消／活動封禁。
- 完整活動編輯、更多申請人篩選、日期與角色搜尋。
- 完整站內通知中心、電郵所有權驗證、忘記密碼（活動列表／詳情發佈時間已支援）。
- 證據改派、保留／刪除流程、惡意程式掃描與內容淨化。
- 備份／還原、依賴漏洞掃描與跨平台安裝驗證。
- 五張圖全部區塊還原、瀏覽器端到端、平板實機及視覺驗證。
- 正式 HTTPS 與公開部署；內建 HTTP Server 只作本機演示。

本機以 HTTP 運行時 Cookie 不含 Secure；只有配置 EC_TLS_CERT 和 EC_TLS_KEY 並啟動 TLS 才加上。
資料庫與文件未做磁碟加密；本機管理員可讀取或修改資料，SQLite 觸發器不是防管理員竄改保證。
目錄權限在 Windows 未等同完整 ACL 管理；不要儲存真實個資。
Stipended 未定義，不實作；系統不處理付款、票務、捐款或結算。
