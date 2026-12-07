# 測試計畫（Test Plan）

| 項目 | 內容 |
|---|---|
| 文件編號 | EC-TP-001 |
| 版本 | 2.0 |
| 狀態 | Baseline（本地示範） |
| 日期 | 2026-10-28 |
| 維護者 | 專案維護者 |
| 適用範圍 | `tests/` 四層自動化測試與 Chromium 驗收 |
| 相關文件 | `TEST-CASES-zh.md`（EC-TC-001）、`README.md`、`test-results/report.md` |
| 歷史快照 | `TEST-RESULTS.json` 為 2026-10-27 交付快照，不代表現況 |

## 變更歷程

| 版本 | 日期 | 變更摘要 |
|---|---|---|
| 1.0 | 2026-10-27 | 首版；四層測試架構完成後建立 |
| 2.0 | 2026-10-28 | 依 ISO/IEC/IEEE 29119-3-lite 重構；新增測試基礎、需求 ID、設計技法、環境矩陣、進入／退出／暫停準則、風險、角色、缺陷管理與指標；案例改穩定 ID；釐清「方法數」與「案例數」的計數語意；修正 `app 程式碼零 diff` 的定位 |

## 1. 目的、讀者與非目標

### 1.1 目的

本計畫定義 Eventcrew v2 自動化測試的範圍、測試基礎、分層策略、設計技法、環境、品質閘門、風險與維護規則。它回答四個問題：

1. 測什麼、不測什麼，以及為什麼。
2. 每一層測試證明什麼，使用哪些設計技法。
3. 什麼條件下可以開始、暫停、恢復與結束測試。
4. 測試失敗時如何分級、阻擋交付與追溯。

### 1.2 讀者

- 測試維護者：新增／調整測試、更新案例文件、執行正式回歸。
- 應用維護者：修正缺陷、評估變更影響、確認回歸範圍。
- 交付審核者：確認品質閘門、風險接受與 baseline 核准。
- 新進貢獻者：理解測試架構與執行方式。

### 1.3 非目標

- 本計畫不是 production 認證、滲透測試報告或效能驗證報告。
- 本計畫不主張 line/branch coverage；文件中的「覆蓋」指需求與行為覆蓋。
- 本計畫不替代 README 的手動演示腳本；兩者互補。

## 2. 測試基礎與範圍

### 2.1 被測系統

Local-only 活動／志工協調示範應用：Python 標準庫 `http.server` + Jinja2 模板 + SQLite，無 Web 框架。測試涵蓋倉庫內全部應用程式碼與模板／靜態資產的**行為**：

`server.py`、`database.py`、`workflows.py`、`event_media.py`、`event_rules.py`、`evidence_routes.py`、`contractor_review.py`、`uploads.py`、`security.py`、`schema.sql`、`templates/`、`static/`。

### 2.2 測試基礎

| 來源 | 用途 |
|---|---|
| `README.md` §2、§3、§4 | 功能承諾、證據流程、既有業務流程；acceptance 旅程的主要追溯來源 |
| `schema.sql`、`database.py` | schema、seed 資料與 fixture 契約（帳號、活動、班次 ID） |
| `pyproject.toml`、`uv.lock` | Python／依賴版本契約 |
| `test-results/report.md` | 每次正式執行的即時結果；本計畫不複製通過／失敗狀態 |

### 2.3 In scope

- **純邏輯**：活動可見度／狀態規則、上傳驗證管線、密碼／email／digest／Argon2 助手。
- **資料庫**：schema 遷移冪等、legacy schema 升級保留資料、audit 觸發器不可變、`log()` 寫入、種子資料與 `categories.json` 一致。
- **子系統 HTTP 邊界**：註冊／會話／CSRF／限流；承包商證據上傳→審核→決策→下載；活動生命週期、排程時窗、媒體；應徵狀態機、候補、出席、聲望；頁面渲染輸出。
- **整機 posture**：CSP、私密路徑、stored XSS、search 注入、封鎖撤銷 session、審計內容、併發搶最後名額。
- **真實 Chromium**：版面（1366／375）、資源載入、console 錯誤。
- **使用者旅程**：README 承諾的旅程，斷言限 UI 可見行為。

### 2.4 Out of scope

- 使用者實際本機資料庫與既有私密上傳；測試**永不觸碰** `instance/`。
- 對外 HTTPS／production 部署；`EC_TLS_CERT`／`EC_TLS_KEY` 僅組態面。
- 負載測試、容量規劃、硬碟耗盡、程序突殺、斷電等韌性情境。
- Firefox／Safari／WebKit；只測 Chromium。
- 無障礙（a11y）稽核、視覺回歸、平板實機與跨平台認證。
- 完整滲透測試；只涵蓋基本 XSS／SQLi／path traversal／Host／私密路徑檢查。
- Line／branch coverage；目前未安裝 coverage 工具，也不以覆蓋率百分比作為閘門。

### 2.5 需求目錄與追溯

本目錄把 README 的行為承諾轉成可引用的需求 ID。案例文件 `TEST-CASES-zh.md` 的「追溯」欄使用這些 ID。

| 需求 ID | 行為／品質屬性 | 主要來源 | 主要驗證層 |
|---|---|---|---|
| R-AUTH-01 | 公開註冊、角色限制、承包商組織欄位 | README §2 | integration、acceptance |
| R-AUTH-02 | 登入／登出、session 輪替、閒置過期、cookie 旗標 | README §2 | integration |
| R-AUTH-03 | CSRF、跨源、角色與擁有權邊界 | README §2 | integration、system、acceptance |
| R-AUTH-04 | 登入限流 8 次／15 分鐘 | README §2、§4 | integration |
| R-AUTH-05 | 密碼／email 規則、Argon2id、token digest | README §2 | unit、integration |
| R-EVID-01 | 承包商證據上傳、重傳、狀態 | README §3 | integration、acceptance |
| R-EVID-02 | 證據下載授權與附件模式 | README §3 | integration、acceptance |
| R-EVID-03 | 職員審核、拒絕、核准、不可重複決策 | README §3 | integration、acceptance |
| R-EVID-04 | 私有檔案隨機名、SHA-256、完整性、不外洩、審計 | README §3 | integration、system |
| R-EVENT-01 | 活動建立、草稿、編輯、送審、核准、公開 | README §2、§3 | integration、system、acceptance |
| R-EVENT-02 | 排程 `publish_at`／`details_at` 與時窗 | README §2 | integration |
| R-EVENT-03 | 活動媒體上傳、刪除、回滾、權限、完整性、容量 | README §2 | integration |
| R-EVENT-04 | 搜尋、清單排序、可見性、封鎖 owner | README §2 | integration、system |
| R-APPL-01 | 應徵、撤回、接納、候補、容量、併發 | README §2、§4 | integration、system、acceptance |
| R-APPL-02 | 出席確認、撤銷、聲望、Senior 重算 | README §2、§4 | integration、system、acceptance |
| R-APPL-03 | 申請人 profile、XSS 轉義、權限 | README §2、§4 | integration、acceptance |
| R-SEC-01 | Host、CSP、靜態路由、私密路徑 | README §2 | system |
| R-SEC-02 | XSS、SQLi、審計敏感資料 | README §2 | unit、integration、system |
| R-SEC-03 | 封鎖與即時 session 撤銷 | README §2、§4 | system、acceptance |
| R-UI-01 | 頁面區塊、CSS、靜態資產 | README §2 | integration、system |
| R-UI-02 | Chromium 版面、資源、console | README §2、§6 | system-browser、acceptance |
| R-DB-01 | schema 遷移、觸發器、種子一致性 | `schema.sql` | integration |

### 2.6 追溯規則

- 每個 in-scope 需求 ID 至少對應一個測試方法；每個測試方法至少引用一個需求 ID。
- 170 個 legacy traceability items 已全數納入追溯；本計畫只在附錄 A 保留遷移結論，不重複維護逐項表。
- 追溯是**行為層級**，不是程式行層級；一個測試方法可含多個斷言，但只列主要需求。
- 需求變更時，先更新本目錄，再更新 `TEST-CASES-zh.md` 的追溯欄與受影響案例。

## 3. 參考文件與術語

### 3.1 參考文件

- `README.md`：功能、限制、手動演示腳本。
- `TEST-CASES-zh.md`：逐案規格、穩定 ID、優先級與追溯。
- `test-results/report.md`：正式執行的即時結果與 traceback。
- `pyproject.toml`、`uv.lock`：依賴與版本。

### 3.2 術語與計數單位

| 術語 | 定義 |
|---|---|
| suite | 測試層級：`unit`、`integration`、`system`、`system-browser`、`acceptance` |
| test method | `unittest` discovery 找到的 `def test_*`；本計畫的 208 單位 |
| test case | `TEST-CASES-zh.md` 中的一個穩定 ID；一般一對一對應 test method |
| subTest | `unittest` 參數化子案例；`system-browser` 的版面矩陣另計 |
| assertion | 單一檢查；不納入 208 計數 |
| baseline | 以固定 seed 建立的快取 SQLite，複製後供測試使用 |
| isolated | 每個 test method 一個 temp DB + server |
| scenario | 每個測試類別共用一個 temp DB + server，方法以 `test_01_…` 保序 |
| P0／P1／P2 | 案例優先級；定義見 §4.3 |
| S1–S4 | 缺陷嚴重度；定義見 §6.4 |
| coverage | 需求／行為覆蓋；**不是** line／branch coverage |
| pass | `unittest` 成功，且正式報告對應 suite 區塊為綠 |

**計數規則：**

- 208 個 test methods = unit 33 + integration 133 + system 17 + system-browser 3 + acceptance 22。
- `system-browser` 的 1 個 method 展開為 38 個版面 subTests（19 條路由 × 2 個寬度），另有 2 個 collector 斷言 method。
- 208 不包含 assertions、subTests、legacy traceability items。
- 任何計數變更都必須同步更新本節、§10、`TEST-CASES-zh.md` 統計與 `README.md` 的「208 方法」字樣。

## 4. 測試策略

### 4.1 分層與責任

| Suite | 判準 | 主要設計技法 | 隔離 | Methods | 參考耗時 | 依賴 |
|---|---|---|---|---|---|---|
| `unit` | 純函式輸入輸出；無網路、無伺服器、無外部檔案 | 決策表、等價分割、邊界值分析 | 無狀態／in-memory | 33 | < 1s | 預設 deps |
| `integration` | 真實 SQLite + 單一子系統 HTTP 邊界 | 狀態轉移、決策表、邊界值、負向／安全 | 每方法或每類別 fresh DB | 133 | ~48s | 預設 deps |
| `system` | 整機 as-deployed：跨子系統、安全 posture、併發 | 情境／golden path、誤用測試、併發 | 每方法或每類別 fresh DB | 17 | ~9s | 預設 deps |
| `system-browser` | 真實 Chromium 的版面、資源、console | 角色 × 視窗矩陣、UI 不變量 | 類別共享 DB + 4 個 browser context | 3（38 subTests） | ~23s | `--group test` + Chromium |
| `acceptance` | README 承諾的使用者旅程；只斷言 UI 可見行為 | 情境測試、狀態轉移、UI oracle | 類別共享 DB + 4 個 browser context | 22 | ~10s | `--group test` + Chromium |

全量正式執行約 90–95 秒（依機器而異）。參考值取自 2026-10-27 的 `test-results/report.md` 時間戳。

### 4.2 設計技法與應用

| 技法 | 應用區域 | 代表案例 |
|---|---|---|
| 決策表／真值表 | 活動可見度、角色／權限矩陣、CSRF 三態 | `is_public`、證據下載五分法、auth 角色邊界 |
| 邊界值分析（BVA） | 密碼 4／12／128／143、email 上限（257 字元拒）、上傳 0／5 MiB+1、圖片 10,011,001 像素、PDF 1／30／31 頁、session 1801 秒、限流 8／9 次 | `unit/test_security`、`unit/test_uploads`、`integration/test_auth` |
| 等價分割 | 合法／非法 MIME、副檔名、畸形 email、檔名禁忌 | `validate_attachment`、`valid_email` |
| 狀態轉移 | 活動 draft→pending→published、證據 pending→rejected→pending→approved、應徵 applied→accepted／waitlisted、出席 confirm→reverse | `test_events_flow`、`test_evidence_flow`、`test_applications_flow` |
| 組合矩陣 | 角色 × 資源 × 視窗寬度 | 證據下載權限、`system-browser` 版面矩陣 |
| 情境／golden path | 跨子系統主線與 README 旅程 | `system/test_golden_path`、`acceptance` |
| 併發 | 最後名額競爭 | `system/test_concurrency` |
| 負向／安全測試 | XSS、SQLi、path traversal、Host、CSP、私密路徑 | `system/test_security_posture`、`unit/test_uploads` |
| 回歸 | 每次正式執行跑完整 suite；沒有另立回歸套件 | `python -m tests all` |

### 4.3 優先級與選測

| 優先級 | 定義 | 使用方式 |
|---|---|---|
| P0 | 阻擋交付：安全繞過、私密資料外洩、資料損毀、核心旅程中斷、併發超賣 | 必須全數通過才可結束測試 |
| P1 | 主要功能、負向、邊界、權限；失敗代表明顯回歸 | 正式執行必須全數通過；例外需書面風險接受 |
| P2 | 呈現、文案、邊緣、非核心頁面 | 正式執行仍須通過；可由審核者核准 waiver |

- P0 集合以 `TEST-CASES-zh.md` 的 `P` 欄為準；runner 目前不提供逐案篩選。
- 快速回饋：`unit` + `system`（約 10 秒）可先確認規則與整機 posture；交付前仍須跑 `all`。
- 選測只改變執行順序與回饋速度，不改變正式退出標準。

### 4.4 隔離、順序與測試資料

- **永不觸碰 `instance/`**：所有 suite 使用 temp SQLite；`tests/support/fixtures.py` 的 baseline 以 `initialise(seed=True)` 建立後快取，測試只複製副本。
- **IsolatedServerTestCase**：每個 test method 新 temp DB + 真實 HTTP server；適合可獨立驗證的行為。
- **ScenarioServerTestCase**：每個類別共用 temp DB + server；方法以 `test_01_…` 編號保序；失敗連鎖僅限該類別。
- **Seed 契約**：baseline 固定帳號 Tim(id=1)、Jerry(id=2)、Alex(id=3)、Sam(id=4)；活動 1 Riverside、2 City Charity Run、3 Community Skills Workshop、4 Harbourside Street Arts Festival、5–13 為 Tim 已確認出席的九場活動。測試若依賴這些 ID，seed 變更必須同步審閱測試。
- **限流隔離**：fresh baseline 重置 `limits`；`test_login_rate_limit_enforced` 另外清空 `limits` 以確保 9 次嘗試的預期序列。
- **時間控制**：unit 以 `now` 注入；整合／系統使用相對 `time.time()` 位移；固定遠期日期只用於建立表單（2030／2031），不作為斷言時鐘。
- **檔案隔離**：私密證據與活動媒體寫在 temp DB 的父目錄；teardown 清除；不使用 repo 的 `instance/private/`。
- **Browser 隔離**：owner／staff／volunteer／guest 各自 browser context；cookie 不共享；console 與 resource collector 只在類別內累積。
- **Acceptance oracle**：HTTP 只用來備料；斷言一律讀頁面可見文本；不得讀 DB。
- **測試密碼**：`tests/support/client.py:PASSWORD` 只用於拋棄式 DB；不得用於日常 `instance/` 示範資料庫。

### 4.5 非功能覆蓋與缺口

| 面向 | 目前覆蓋 | 缺口／限制 |
|---|---|---|
| 安全 | CSRF、跨源、Host、CSP、stored XSS、SQLi、path traversal、私密路徑、審計紅線、session 撤銷 | 非完整滲透測試；不含惡意 PDF 淨化、惡意程式掃描、TLS 實測 |
| 併發 | 最後名額 2 執行緒競爭 | 無長時間壓力、無多程序、無資料庫鎖競爭矩陣 |
| 相容性 | Chromium headless；1366／375 | 無 Firefox／Safari／WebKit、無平板實機、無視覺回歸 |
| 效能 | 套件耗時軟預算 | 無 load test、無 Latency／吞吐量 SLA、無前端 Core Web Vitals 預算 |
| 無障礙 | 無 | 未執行 axe／ Lighthouse a11y；不在本次交付範圍 |
| 韌性 | 無 | 無磁碟耗盡、程序突殺、斷電、備份還原 |
| 可觀測性 | `report.md`、browser failure screenshot | acceptance 失敗不自動截圖；無 trace／video／network HAR |
| 覆蓋率 | 需求／行為追溯 | 無 line／branch coverage；不以百分比作閘門 |

## 5. 環境與工具

### 5.1 環境矩陣

| 項目 | 要求 | 驗證方式 |
|---|---|---|
| 作業系統 | Windows 為主要開發環境；其他平台未認證 | 實際執行 |
| Python | >= 3.14 | `pyproject.toml`、`uv run python --version` |
| 套件管理 | `uv` + 已提交的 `uv.lock` | `uv sync`／`uv run` |
| 執行期依賴 | jinja2、argon2-cffi、pillow、pypdf | `pyproject.toml` |
| 測試依賴 | playwright 1.51.0、ruff 0.17.3（`test` group） | `pyproject.toml`、`uv.lock` |
| Browser | Chromium（Playwright 1.51.0 對應版本）、headless、`--no-sandbox` | `uv run --group test playwright install chromium` |
| Server | `127.0.0.1:<ephemeral>`；Host 必須精確符合；測試走 HTTP | `tests/support/harness.py` |
| TLS | 測試不啟用；只有 `EC_TLS_CERT` + `EC_TLS_KEY` 才走 TLS | `server.py`、`start_demo.py` |
| 資料 | temp SQLite + baseline seed；不使用 `instance/` | `tests/support/fixtures.py` |
| 網路 | 不需要外部網路；`example.test` 只作為虛構 URL | 測試設計 |
| 報告 | `test-results/report.md`（gitignored）；失敗截圖 `failure-*.png` | `.gitignore`、`tests/support/harness.py` |

### 5.2 安裝與執行命令

```bash
uv sync --group test
uv run --group test playwright install chromium

uv run python -m tests                                  # unit + integration + system（HTTP）
uv run python -m tests unit                             # 單層
uv run python -m tests integration
uv run python -m tests system
uv run --group test python -m tests system-browser      # Chromium 版面
uv run --group test python -m tests acceptance          # README 旅程
uv run --group test python -m tests all                 # 全部五個 suite
```

除錯命令（只輸出 console，不寫報告）：

```bash
uv run python -m tests unit.test_event_rules            # 單模組定位
uv run python -m unittest tests.unit.test_event_rules   # 原生 unittest
```

- 一律從 repo root 執行；flat import 依賴 root 可匯入。
- `uv run --group test` 會同步 test group，但**不會**自動安裝 Chromium binary；缺 browser 時仍會 exit 2。
- 瀏覽器 suite 的 readiness 檢查會嘗試 launch Chromium；缺套件或 binary 都會被視為環境錯誤。
- 未知 target 也回傳 exit 2。

### 5.3 Exit codes

| 代碼 | 意義 |
|---|---|
| 0 | 全部通過 |
| 1 | 任一測試失敗／錯誤 |
| 2 | 環境錯誤（缺 test group、缺 Chromium、未知 target）；與測試失敗明確區分 |

### 5.4 報告與產出物

- 單一報告 `test-results/report.md`；每個 suite 一個 `<!-- suite:X -->…<!-- /suite:X -->` 錨點區塊。
- 正式整層執行只重寫自己的區塊與彙總列；其他 suite 保留上次狀態與時間戳。
- 區塊內依模組分節，列通過測試名；失敗時列名稱 + traceback。
- `system-browser` 版面失敗自動截圖 `test-results/failure-<role>-<width>.png`。
- 單模組定位與原生 `unittest` 永不改動報告。
- `test-results/` 已 gitignore；交付時若要保存證據，應另外歸檔報告與截圖。
- 報告錨點是機器介面，人工編輯時不得破壞。

## 6. 品質閘門

### 6.1 進入準則（Entry）

1. 應用程式碼與測試程式碼在可建置狀態；`uv.lock` 與 `pyproject.toml` 一致。
2. `uv sync --group test` 成功；瀏覽器 suite 已安裝 Chromium。
3. baseline seed 可建立；temp DB 可寫入；`instance/` 未被修改。
4. `test-results/report.md` 的 suite 錨點完整；沒有手工破壞。
5. 本次變更已知道影響範圍；必要時先跑受影響的單層或單模組。

### 6.2 退出準則（Exit）

1. `uv run --group test python -m tests all` exit 0。
2. `test-results/report.md` 五個 suite 區塊全綠：0 failed、0 errors。
3. 所有 P0 案例通過；沒有未結案的 S1／S2 缺陷。
4. P1 waiver 有書面風險接受；P2 waiver 由審核者核准。
5. 208 個 test methods 與 38 個版面 subTests 的計數與文件一致。
6. 170／170 legacy traceability items 仍可對應到現存 test method。
7. 沒有未解釋的 flake；所有重跑都有紀錄。
8. 耗時在軟預算內：unit < 1s；全量 ≤ 120s（參考約 95s）。超過 2 倍需調查。
9. 報告錨點完整；失敗截圖只在失敗時產生。
10. 交付摘要包含 commit、報告、文件版本與已知限制。

### 6.3 暫停與恢復（Suspension／Resumption）

| 暫停條件 | 動作 | 恢復條件 |
|---|---|---|
| 缺 test group、Playwright 或 Chromium（exit 2） | 停止正式執行；安裝依賴與 browser | `playwright_ready()` 成功 |
| baseline seed 失敗或 temp DB 不可寫 | 停止；檢查 `schema.sql`／seed／磁碟權限 | baseline 可重建 |
| 應用程式無法啟動或 port 配置失敗 | 停止；檢查 `build_server()`／Host／port | server 可啟動 |
| `report.md` 錨點損壞 | 停止；修復或重建報告骨架 | 五個錨點完整 |
| 發現 S1 安全缺陷 | 可繼續收集證據，但不得簽核 | 修復並回歸後重跑 |
| 大範圍 flake（同一 suite 多次非 deterministic 失敗） | 暫停該 suite；分離環境與產品因素 | 原因釐清並修正 |

恢復後至少重跑受影響 suite；簽核前必須跑完整 `all`。

### 6.4 缺陷嚴重度與阻擋規則

| 嚴重度 | 定義 | 例子 | 退出影響 |
|---|---|---|---|
| S1 Critical | 認證繞過、私密證據外洩、資料損毀、應用無法啟動 | SQLi 登入成功、`/evidence/.../download` 未授權可讀、audit 被刪 | 阻擋 |
| S2 Major | 核心旅程中斷、權限錯誤、完整性檢查失效、併發超賣 | 核准後仍不可見、錯角色可決策、損壞檔案回 200、最後名額 2 人 accepted | 阻擋 |
| S3 Minor | 非核心功能錯誤、驗證訊息錯誤、單一視窗版面問題 | 空說明未回 400、375px 溢出 | 可 waiver |
| S4 Cosmetic | 文案、樣式、非功能美觀問題 | 標題錯字、顏色不一致 | 可 waiver |

- 分流：測試維護者初判 → 應用維護者確認 → 審核者接受風險。
- 修復後先跑受影響案例，再跑完整 `all`；不得只重跑失敗方法就簽核。
- 缺陷記錄至少含：案例 ID、嚴重度、環境、重現步驟、期望／實際、traceback 或截圖。

### 6.5 Flake 政策

- 任何非 deterministic 失敗先視為缺陷，不預設為 flake。
- 允許一次重跑以區分環境與產品因素；重跑原因與結果必須記錄。
- 不得用自動 retry 掩蓋不穩定測試；目前 runner 沒有 retry 機制。
- 已知時間／網路敏感點：`networkidle` settle、限流計數、相對時間位移、browser resource timing。
- 連續兩次相同失敗視為穩定重現；連續兩次不同結果視為 flake，需開缺陷調查。

## 7. 風險、假設與依賴

### 7.1 風險登錄

| ID | 風險 | 影響 | 緩解 |
|---|---|---|---|
| RK-01 | Python 3.14／uv／依賴漂移 | 無法重現、測試行為改變 | 提交 `uv.lock`；變更依賴需 review；必要時 `uv sync --frozen` |
| RK-02 | Playwright 與 Chromium binary 版本不一致 | browser suite exit 2 或行為差異 | 固定 playwright 1.51.0；明列 `playwright install chromium` |
| RK-03 | Scenario 類別共享 DB，失敗連鎖 | 一個失敗造成後續多個假失敗 | 類別保持小；只有流程相依才用 Scenario；traceback 判讀連鎖 |
| RK-04 | Seed ID 被測試硬編碼 | seed 一改就大量失敗 | 文件化 fixture 契約；seed 變更同步審閱測試 |
| RK-05 | 限流跨測試污染 | 登入測試隨機 429 | fresh baseline；必要時清 `limits`；不重複手動登入 |
| RK-06 | 時間相依測試 | 跨日／時區／慢機器失敗 | `now` 注入；相對時間；固定遠期表單值 |
| RK-07 | 報告錨點被人工破壞 | 報告無法合并、歷史區塊遺失 | 錨點視為機器介面；文件與 review 檢查 |
| RK-08 | Browser flake（資源載入、networkidle） | 間歇失敗 | 等 load state；失敗截圖；flake 政策 |
| RK-09 | Windows 路徑／檔案鎖與 POSIX 差異 | 檔案刪除或 temp cleanup 失敗 | 使用 `pathlib`；temp dir；teardown 容忍 |
| RK-10 | 測試通過被誤讀為 production 安全保證 | 過度承諾 | 文件明列 out of scope；README 限制；不以測試取代滲透測試 |
| RK-11 | 方法數掩蓋 subTest 覆蓋 | 3 個 browser method 被低估 | 分開報告 methods 與 38 subTests |
| RK-12 | 缺少 line coverage | 無法量化程式碼覆蓋 | 以需求／行為追溯為主；未來可選 coverage 工具，但不作為本次閘門 |

### 7.2 假設

- 使用虛構資料；不儲存真實個資、憑證或私密文件。
- 只支援本機 HTTP；TLS／production 不在本次範圍。
- 只測 Chromium；不承諾跨瀏覽器一致。
- 單機 SQLite；不測分散式或多程序資料庫。
- 所有命令從 repo root 執行。
- `instance/` 是使用者資料，測試不得讀寫。
- `TEST-RESULTS.json` 是歷史快照，不是 live state。
- 本文件由專案維護者自我審核；團隊擴編後應改為獨立審核。

### 7.3 依賴

- `uv`、Python >= 3.14、已同步的 `uv.lock`。
- jinja2、argon2-cffi、pillow、pypdf。
- playwright 1.51.0 + Chromium binary（browser suites）。
- Windows（主要）或相容檔案系統；可寫 temp 目錄。
- 可用的 loopback 網路與 ephemeral port。
- `schema.sql`、`categories.json`、`static/` 在 repo root 可讀。

### 7.4 已知限制

- README §3 的手動步驟引用 `examples/organisation.png`，但 repo 內沒有 `examples/`；自動化 acceptance 改用產生的 PNG。手動演示需自備替代圖。
- Acceptance 失敗只留 traceback，沒有自動截圖；只有 `system-browser` 版面失敗會截圖。
- 邊界值分析目前只測部分端點：5 MiB 與 10M 像素只測超限拒絕，未測剛好上限接受；email 只測 257 字元拒絕，未測 254 字元接受。
- `system-browser` 的 console／resource 斷言依賴同類別先跑 `test_layout_matrix`；單獨選測時 collector 為空，說服力有限。
- 沒有 CI pipeline；正式執行目前是本機命令。未來若加 CI，必須沿用同一 runner 與報告格式。
- 沒有 line／branch coverage、沒有 mutation testing、沒有視覺回歸。
- `test-results/` 不進版控；交付證據需另外歸檔。

## 8. 角色與職責

| 角色 | 職責 | 目前安排 |
|---|---|---|
| 測試維護者 | 維護 suite registry、案例文件、報告格式、flake 分流 | 專案維護者 |
| 應用維護者 | 修正缺陷、評估變更影響、提供回歸範圍 | 專案維護者 |
| 審核者 | 核准 baseline、接受 P1／P2 waiver、簽核退出 | 專案維護者（本地示範自我審核） |
| 執行者 | 依 §5.2 跑正式 suite、保存報告與截圖 | 任何貢獻者 |

團隊擴編後建議拆分測試維護與應用維護，避免自我審核盲點。

## 9. 指標與報告

### 9.1 指標

| 指標 | 定義 | 目標 | 目前 baseline |
|---|---|---|---|
| Test methods | `unittest` discovery 的 `def test_*` 數 | 208，變更需同步文件 | 208 |
| Suite 分佈 | unit 33／integration 133／system 17／system-browser 3／acceptance 22 | 與 registry 一致 | 一致 |
| Browser subTests | 19 條角色路由 × 2 寬度 | 38 | 38 |
| Legacy traceability | 170 項 legacy 對應 | 170／170 | 170／170 |
| 需求追溯 | §2.5 的 R-ID 都有案例 | 100% | 100% |
| Pass rate | 正式 `all` 的通過率 | 100% | 208／208（2026-10-27） |
| Skips | 未核准的 skip | 0 | 0 |
| 耗時 | unit／全量 | unit < 1s；全量 ≤ 120s | 約 95s |
| Flake | 非 deterministic 失敗 | 0 未解釋 | 0 |
| 缺陷 | 未結案 S1／S2 | 0 | 0 |
| Line／branch coverage | 未量測 | N/A | 未量測 |

### 9.2 報告方式

- 每次正式整層執行更新 `test-results/report.md` 對應區塊。
- 失敗時附測試 ID、traceback；browser 版面失敗附截圖。
- 交付摘要至少含：commit、執行命令、五個 suite 的通過數、耗時、open defects、waiver、已知限制。
- 文件版本（EC-TP-001／EC-TC-001）與報告一併交付。
- 不把 pass／fail 狀態寫進案例文件，避免與即時報告漂移。

### 9.3 審閱頻率

- 每次新增／刪除 test method、改變 suite 分層、改變依賴或 seed：更新文件並重跑 `all`。
- 每次交付前：確認計數、追溯、風險與 waiver。
- 每季或每次架構變更：檢查 out of scope 與已知限制是否仍成立。

## 10. 套件覆蓋摘要

### 10.1 unit（33）

| 模組 | 數 | 涵蓋功能 |
|---|---|---|
| `test_event_rules` | 6 | `release_at`（max 語意、None／0）、`is_public` 真值表、`display_status` 四態 |
| `test_security` | 12 | SHA-256 digest、密碼 12–128 與四字元類、email 格式與長度、Argon2id 往返與壞 hash |
| `test_uploads` | 15 | urlencoded／multipart 解析、重複欄位、Transfer-Encoding、Content-Type、副檔名 × MIME、5 MiB 邊界、Pillow 假圖／像素炸彈、pypdf 頁數／假簽章、checksum |

### 10.2 integration（133）

| 模組 | 數 | 涵蓋功能（主要） |
|---|---|---|
| `test_database` | 5 | 遷移冪等、legacy 升級保留資料、audit 觸發器、`log()`、seed ↔ `categories.json` |
| `test_auth` | 28 | 註冊角色限制、弱密碼、Argon2id、登入／登出、session 輪替、cookie、CSRF、跨源、限流、角色邊界、錯誤頁 |
| `test_evidence_flow` | 42 | 證據頁權限、上傳驗證矩陣、隨機儲存名、SHA-256、審核者指派、重複 409、下載權限五分法、拒絕→重傳→核准、審計、完整性 409 |
| `test_events_flow` | 40 | 活動生命週期、排程時窗、媒體上傳／刪除／回滾、權限、完整性、清單排序、banned owner、預約發佈 |
| `test_applications_flow` | 15 | 應徵／重複／錄取／候補／遞補、未來出席、跨使用者／跨承包商、出席→Senior、reversal、profile XSS、distinct 完成數 |
| `test_rendering` | 3 | 頁面區塊不重複、`.status-*` 七態、webp RIFF 簽章 |

### 10.3 system（17）

| 模組 | 數 | 涵蓋功能 |
|---|---|---|
| `test_security_posture` | 11 | CSP、偽造 Host、path traversal、私密 DB／憑證／原始碼、stored XSS、search 注入、封鎖撤銷 session、審計紅線 |
| `test_golden_path` | 5 | 公開首頁、分類、guide／CSS、全角色頁面可達、志工成長主線 |
| `test_concurrency` | 1 | 2 執行緒搶最後名額；[303, 409]；僅一筆 accepted |

### 10.4 system-browser（3 methods／38 subTests）

| 模組 | 數 | 涵蓋功能 |
|---|---|---|
| `test_browser` | 3 | 4 角色、19 條角色路由（guest 3／owner 6／staff 7／volunteer 3）× 2 寬度 = 38 subTests：無橫向溢出、單一 `<h1>`、側欄無壞錨點、圖片載入；0 console error；0 失敗 subresource。自足 fixture 以 HTTP 備料 |

### 10.5 acceptance（22）

| 旅程 | 數 | 追溯 |
|---|---|---|
| `ContractorOnboarding` | 13 | README §3、§4：註冊→證據→拒絕→重傳→核准→建活動→送審→公開搜尋 |
| `VolunteerGrowth` | 7 | README §4：登入→profile→應徵→業主檢視→候補→遞補→容量衝突 |
| `StaffGovernance` | 2 | README §2：審核決策、封鎖即時撤銷 session |

### 10.6 邊界與負向覆蓋亮點

| 區域 | 已覆蓋邊界 |
|---|---|
| 密碼 | 4 字元（拒）、12 字元（收）、128 字元（收）、143 字元（拒）、缺字元類、空白 |
| Email | `a@b.test`（收）、六種畸形（拒）、257 字元（拒） |
| 上傳 | 0 bytes、5 MiB+1（拒）；10,011,001 像素（拒）；PDF 1／30／31 頁；假 PNG、假 PDF、exe、路徑檔名、CRLF |
| Session | 登入輪替、舊 cookie、1801 秒閒置、登出、封鎖撤銷 |
| 限流 | 8 次 401、第 9 次 429 |
| 排程 | `publish_at`／`details_at` 未到、到期、端點相等 |
| 容量 | 候補不占位、滿位 409、併發僅一人 accepted |

### 10.7 覆蓋聲明

本計畫的「覆蓋」是需求與行為覆蓋：§2.5 的每個 R-ID 都有案例，170 項 legacy 都可對應。它不是程式碼行覆蓋，也不代表所有輸入空間都已窮盡。

## 11. 維護規則

1. 新增測試模組 → 在 `tests/support/harness.py` 的 `SUITES` 字典註冊。
2. 測試類選型：`IsolatedServerTestCase`（每方法獨立 DB + server）優先；只有流程相依才用 `ScenarioServerTestCase`，方法以 `test_01_…` 保序。
3. `REPO_ROOT` 只在 `tests/__init__.py` 定義；檔案讀寫一律錨定，不依賴 CWD。
4. 風格跟隨所在檔案：`server.py`／`tests*.py` 單引號、密排版；`contractor_review.py`／`evidence_routes.py` PEP8 雙引號。無行內註解。
5. 報告錨點 `<!-- suite:X -->` 是機器介面；人工編輯不得破壞。
6. 案例 ID 穩定：新增用下一個序號；刪除標記 `retired`，不得重用；不得因插入案例而重編號。
7. 任何 method 數變更 → 同步 §3.2、§10、`TEST-CASES-zh.md` 統計、`README.md` 的「208 方法」。
8. 任何需求變更 → 更新 §2.5 R-ID 與案例追溯欄；新增需求必須有案例，新增案例必須有 R-ID。
9. 依賴或 Python 版本變更 → 更新 §5.1、§7.3 與 `uv.lock`。
10. 每次文件變更 → 更新變更歷程；baseline 變更需重新簽核。
11. 新增案例檢查清單：有穩定 ID、P、類型、前置／資料、操作、可觀察期望、R-ID；若屬 scenario，標明依賴案例。
12. 若新增 browser method，必須說明是否依賴 collector；若依賴，文件要標註執行順序。

## 12. 核准

| 角色 | 姓名／身份 | 日期 | 結論 |
|---|---|---|---|
| 測試維護者 | 專案維護者 | 2026-10-28 | Baseline |
| 應用維護者 | 專案維護者 | 2026-10-28 | 無應用程式碼變更 |
| 審核者 | 專案維護者（本地示範自我審核） | 2026-10-28 | 核准作為本地 baseline |

> 團隊導入時應改為獨立審核，並把 waiver、缺陷與報告歸檔到交付紀錄。

## 附錄 A：Legacy 遷移與一次性驗收

- 遷移前 legacy traceability items：170 = `tests.py` 59 + `tests_evidence.py` 42 + `tests_new_features.py` 13 + `tests_workflows.py` 33 + `tests_browser.py` 23 個呼叫點。
- 遷移後 100% 對應到四層 test methods。
- 遷移當時的一次性驗收條件：應用程式碼零 diff（`git diff` 不含 `server.py`、`database.py` 等應用模組）。這是**遷移驗收條件**，不是日後每次交付的長期通過標準。
- 遷移完成日：2026-10-27。之後的功能變更允許修改應用程式碼，但必須同步更新測試、追溯與文件。
