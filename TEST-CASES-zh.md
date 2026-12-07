# 測試案例規格（Test Case Specification）

| 項目 | 內容 |
|---|---|
| 文件編號 | EC-TC-001 |
| 版本 | 2.0 |
| 狀態 | Baseline（本地示範） |
| 日期 | 2026-10-28 |
| 維護者 | 專案維護者 |
| 涵蓋範圍 | `tests/` 全部 208 個 test methods；`system-browser` 另含 38 個版面 subTests |
| 相關文件 | `TEST-PLAN-zh.md`（EC-TP-001）、`README.md` |
| 即時狀態 | `test-results/report.md`；本文件不記錄 pass／fail，避免與報告漂移 |

## 變更歷程

| 版本 | 日期 | 變更摘要 |
|---|---|---|
| 1.0 | 2026-10-27 | 首版；逐案說明 208 個測試方法 |
| 2.0 | 2026-10-28 | 改為穩定案例 ID（`TC-<LEVEL>-<AREA>-<NNN>`）；每案補優先級、類型、前置／資料、操作、可觀察期望與需求追溯；補齊順序類的依賴；移除行號式編號；與 `TEST-PLAN-zh.md` 的需求 ID 對齊 |

## 1. 使用說明

### 1.1 範圍

本文件是 `tests/` 的逐案規格。命令、分層判準、環境、品質閘門與風險見 `TEST-PLAN-zh.md`。案例以 `unittest` discovery 的 test method 為最小單位；`system-browser` 的 `subTest` 矩陣另計。

### 1.2 ID 規則

格式：`TC-<LEVEL>-<AREA>-<NNN>`。

- `LEVEL`：`UNIT`、`INT`、`SYS`、`ACC`。
- `AREA`：模組或旅程代碼，見 §1.3。
- `NNN`：三位數序號，從 `001` 起。
- ID 一旦發佈即穩定：新增案例用下一個序號；刪除案例標記 `retired`，不得重用；不得因插入案例而重編號。
- `system-browser` 的 3 個 method 各有一個 ID；38 個版面 subTests 不另發 ID。

### 1.3 套件與 ID 對照

| Suite | 區域代碼 | 模組／旅程 | 案例數 | ID 範圍 |
|---|---|---|---|---|
| unit | `ER` | `tests/unit/test_event_rules.py` | 6 | `TC-UNIT-ER-001`–`006` |
| unit | `SEC` | `tests/unit/test_security.py` | 12 | `TC-UNIT-SEC-001`–`012` |
| unit | `UP` | `tests/unit/test_uploads.py` | 15 | `TC-UNIT-UP-001`–`015` |
| integration | `DB` | `tests/integration/test_database.py` | 5 | `TC-INT-DB-001`–`005` |
| integration | `AUTH` | `tests/integration/test_auth.py` | 28 | `TC-INT-AUTH-001`–`028` |
| integration | `EVD` | `tests/integration/test_evidence_flow.py` | 42 | `TC-INT-EVD-001`–`042` |
| integration | `EVT` | `tests/integration/test_events_flow.py` | 40 | `TC-INT-EVT-001`–`040` |
| integration | `APP` | `tests/integration/test_applications_flow.py` | 15 | `TC-INT-APP-001`–`015` |
| integration | `RND` | `tests/integration/test_rendering.py` | 3 | `TC-INT-RND-001`–`003` |
| system | `SEC` | `tests/system/test_security_posture.py` | 11 | `TC-SYS-SEC-001`–`011` |
| system | `GP` | `tests/system/test_golden_path.py` | 5 | `TC-SYS-GP-001`–`005` |
| system | `CON` | `tests/system/test_concurrency.py` | 1 | `TC-SYS-CON-001` |
| system-browser | `BRW` | `tests/system/test_browser.py` | 3 | `TC-SYS-BRW-001`–`003` |
| acceptance | `CO` | `ContractorOnboarding` | 13 | `TC-ACC-CO-001`–`013` |
| acceptance | `VG` | `VolunteerGrowth` | 7 | `TC-ACC-VG-001`–`007` |
| acceptance | `SG` | `StaffGovernance` | 2 | `TC-ACC-SG-001`–`002` |
| **合計** |  |  | **208** |  |

### 1.4 優先級

| 代碼 | 定義 |
|---|---|
| P0 | 阻擋交付：安全繞過、私密資料外洩、資料損毀、核心旅程中斷、併發超賣。必須全數通過。 |
| P1 | 主要功能、負向、邊界、權限。正式執行必須通過；例外需書面風險接受。 |
| P2 | 呈現、文案、邊緣、非核心頁面。仍須通過；可由審核者核准 waiver。 |

### 1.5 類型代碼

| 代碼 | 意義 |
|---|---|
| `F` | 功能／正向 |
| `B` | 邊界值 |
| `N` | 負向／錯誤輸入 |
| `S` | 安全／權限／濫用 |
| `ST` | 狀態轉移／流程 |
| `C` | 並發 |
| `U` | UI／版面／輸出 |
| `DB` | 資料庫／持久化 |
| `M` | 遷移／升級 |
| `DT` | 決策表／真值表 |

### 1.6 共同夾具與資料契約

| 代號 | 內容 |
|---|---|
| `BASE` | 快取 seeded baseline 的副本。固定帳號：Tim(id=1, volunteer)、Jerry(id=2, contractor approved)、Alex(id=3, staff)、Sam(id=4, volunteer)。固定活動：1 Riverside Arts Festival、2 City Charity Run、3 Community Skills Workshop、4 Harbourside Street Arts Festival、5–13 為 Tim 已確認出席的九場活動。密碼常數見 `tests/support/client.py:PASSWORD`，僅供拋棄式 DB。 |
| `ISO` | `IsolatedServerTestCase`：每個 test method 一個 temp DB + 真實 HTTP server；teardown 清除。 |
| `SCN` | `ScenarioServerTestCase`：每個類別共用 temp DB + server；方法以 `test_01_…` 保序；失敗連鎖限於該類別。 |
| `PNG` | `tests/support/fixtures.py:image_bytes()`：32×24 RGB PNG。 |
| `JPEG` | 測試內即時產生：32×32 RGB JPEG。 |
| `PDF(n)` | `tests/support/fixtures.py:pdf_bytes(n)`：n 頁空白 PDF。 |
| `MP` | `tests/support/fixtures.py:multipart()`：隨機 boundary 的 multipart/form-data。 |
| `UI` | Playwright Chromium，headless，`--no-sandbox`；owner／staff／volunteer／guest 四個 browser context；預設 1366×900；UI 斷言只讀頁面可見內容。 |
| `PW` | 需要 `test` dependency group 與 Chromium binary。 |

### 1.7 閱讀方式與限制

- 「操作 → 期望」欄同時列出步驟與可觀察結果；多個斷言以分號分隔。
- 順序類的「前置／資料」會標明依賴哪個案例 ID；`SCN` 類別共用狀態，失敗會連鎖。
- `system-browser` 的 `test_no_page_script_errors` 與 `test_no_failed_resources` 依賴同類別先跑 `test_layout_matrix`（字母序）；單獨選測時 collector 為空，說服力有限。
- Acceptance 的 HTTP 只用來備料；斷言一律讀頁面文本，不讀 DB。
- 不在本文件記錄即時 pass／fail；請看 `test-results/report.md`。
- 沒有 line／branch coverage；「覆蓋」指需求／行為追溯。

## 2. unit（33）

`unit` 為純函式測試，無 HTTP、無 SQLite 檔案；上傳測試使用 in-memory bytes。

### 2.1 `tests/unit/test_event_rules.py`（6）

決策表／真值表覆蓋活動可見度與顯示狀態；`now` 由參數注入。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-UNIT-ER-001 | P1 | DT | `ReleaseAt.test_max_of_publish_and_details` | 純函式；無 fixture | `release_at({'publish_at':5,'details_at':9})` → `9`；`(9,5)` → `9` | R-EVENT-02 |
| TC-UNIT-ER-002 | P2 | B | `ReleaseAt.test_none_falls_back_to_zero_semantics` | 純函式 | 兩邊 `None` → `0`；單邊 `None` → 取另一邊；`0/0` → `0`；不得拋錯 | R-EVENT-02 |
| TC-UNIT-ER-003 | P0 | DT | `IsPublic.test_true_when_published_active_approved_and_released` | `PUBLISHED` + `OWNER_OK`；`now=100` | `is_public(...)` → `True`（published、owner active/approved、已 release） | R-EVENT-01 |
| TC-UNIT-ER-004 | P0 | DT | `IsPublic.test_false_for_each_violation` | `now=100` | 逐一打破條件：event `None`、owner `None`、status `draft`、owner `banned`、review `pending` → 全 `False` | R-EVENT-01 / R-EVENT-04 |
| TC-UNIT-ER-005 | P0 | B | `IsPublic.test_false_before_release_window` | `publish_at=200`、`details_at=300`；`now=100` 與 `now=300` | `now=100` → `False`；`now=300`（端點）→ `True` | R-EVENT-02 |
| TC-UNIT-ER-006 | P1 | DT | `IsPublic.test_display_status_rules` | `now=100`；draft、banned owner、pending owner、未來 release、到期 | `draft` → `draft`；owner 異常 → `unavailable`；未到期 → `scheduled`；到期 → `published` | R-EVENT-01 / R-EVENT-02 |

### 2.2 `tests/unit/test_security.py`（12）

安全助手的邊界與等價分割；Argon2id 使用真實 hasher，但無 DB。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-UNIT-SEC-001 | P1 | S | `Digest.test_matches_sha256_hex` | `digest('abc')` | 等於 `hashlib.sha256(b'abc').hexdigest()` | R-AUTH-05 |
| TC-UNIT-SEC-002 | P1 | S | `Digest.test_deterministic_and_diverging` | `digest('x')`、`digest('y')` | 同輸入同輸出；`x` 與 `y` 不同 | R-AUTH-05 |
| TC-UNIT-SEC-003 | P1 | B | `ValidPassword.test_accepts_12_char_mixed` | `'Abcdef123456!'`（12 字元、四類） | `valid_password(...)` → `True` | R-AUTH-05 |
| TC-UNIT-SEC-004 | P1 | N | `ValidPassword.test_rejects_short` | `'Ab1!'`（4 字元） | `False` | R-AUTH-05 |
| TC-UNIT-SEC-005 | P1 | N | `ValidPassword.test_rejects_missing_class` | 缺小寫、缺大寫、缺數字、缺符號各一 | 四者全 `False` | R-AUTH-05 |
| TC-UNIT-SEC-006 | P1 | N | `ValidPassword.test_rejects_whitespace_symbol_and_overlong` | `'Abcdef12345\t'`；`'Abcdef123456!'*11`（143 字元） | 含 tab／超過 128 → 全 `False` | R-AUTH-05 |
| TC-UNIT-SEC-007 | P2 | B | `ValidPassword.test_accepts_128_char` | `'Ab1!'*32`（128 字元） | `True`（上限端點） | R-AUTH-05 |
| TC-UNIT-SEC-008 | P2 | F | `ValidEmail.test_accepts_simple` | `'a@b.test'` | `True` | R-AUTH-05 |
| TC-UNIT-SEC-009 | P1 | N | `ValidEmail.test_rejects_malformed` | `'a b@c.test'`、`'@b.test'`、`'a@'`、`'a@b'`、`'a@b.'`、`'a b'` | 六者全 `False` | R-AUTH-05 |
| TC-UNIT-SEC-010 | P2 | B | `ValidEmail.test_rejects_over_254` | `'a'*250 + '@b.test'`（257 字元） | `False` | R-AUTH-05 |
| TC-UNIT-SEC-011 | P0 | S | `Verify.test_roundtrip_and_reject` | `HASHER.hash(STRONG)`；正確／錯誤密碼 | hash 前綴 `$argon2id$`；正確 → `True`；錯誤 → `False` | R-AUTH-05 |
| TC-UNIT-SEC-012 | P1 | N | `Verify.test_garbage_hash_returns_false` | `'$argon2id$garbage'` | `verify(...)` → `False`，不得拋例外 | R-AUTH-05 |

### 2.3 `tests/unit/test_uploads.py`（15）

表單解析與附件驗證；不寫入磁碟，使用 in-memory bytes。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-UNIT-UP-001 | P2 | F | `ReadForm.test_urlencoded_roundtrip` | body `a=1&b=2`；`application/x-www-form-urlencoded` | `read_form(...)` → `({'a':'1','b':'2'}, {})` | R-EVID-01 |
| TC-UNIT-UP-002 | P1 | N/S | `ReadForm.test_rejects_duplicate_fields` | body `a=1&a=2` | `UploadProblem.code == 400` | R-EVID-01 |
| TC-UNIT-UP-003 | P1 | N/S | `ReadForm.test_rejects_transfer_encoding` | `Transfer-Encoding: chunked` | `UploadProblem.code == 400` | R-EVID-01 |
| TC-UNIT-UP-004 | P1 | N | `ReadForm.test_rejects_wrong_content_type` | `Content-Type: application/json` | `UploadProblem.code == 415` | R-EVID-01 |
| TC-UNIT-UP-005 | P1 | F | `ReadForm.test_multipart_files_and_fields` | `MP`；`note=hello`；`a.png` + `image/png` + `PNG` | `fields['note']=='hello'`；`files['attachment']['filename']=='a.png'` | R-EVID-01 |
| TC-UNIT-UP-006 | P2 | N | `ValidateAttachment.test_empty_item_rejected` | `item=None` | `UploadProblem.code == 400` | R-EVID-01 |
| TC-UNIT-UP-007 | P1 | S/N | `ValidateAttachment.test_bad_filenames_rejected` | `../a.png`、`a/b.png`、`a\b.png`、空字串、181 字元、`a\r.png` | 全 `400` | R-EVID-01 / R-SEC-02 |
| TC-UNIT-UP-008 | P0 | S | `ValidateAttachment.test_suffix_mime_mismatch_rejected` | `a.exe` + `image/png`；`a.png` + `application/pdf` | 全 `415` | R-EVID-01 / R-SEC-02 |
| TC-UNIT-UP-009 | P1 | B | `ValidateAttachment.test_size_boundaries` | 空 bytes；`MAX_FILE_BYTES + 1`（5 MiB+1） | 全 `413` | R-EVID-01 |
| TC-UNIT-UP-010 | P0 | S | `ValidateAttachment.test_fake_image_rejected` | 檔名 `a.png`、MIME `image/png`、內容 `b'not an image'` | `415` | R-EVID-01 / R-SEC-02 |
| TC-UNIT-UP-011 | P1 | F | `ValidateAttachment.test_real_png_accepted_with_checksum` | `PNG` | 回傳 `('a.png', '.png', sha256(PNG))` | R-EVID-01 / R-EVID-04 |
| TC-UNIT-UP-012 | P1 | F | `ValidateAttachment.test_real_jpeg_accepted` | `JPEG`；檔名 `a.jpg` | 回傳 suffix `.jpg` | R-EVID-01 |
| TC-UNIT-UP-013 | P0 | S/B | `ValidateAttachment.test_pixel_cap_rejected` | 10001×1001 PNG（10,011,001 像素） | `415`（超過 10M 像素） | R-EVID-01 / R-SEC-02 |
| TC-UNIT-UP-014 | P0 | S | `ValidateAttachment.test_fake_pdf_rejected` | `%PDF-1.4\nnot a pdf\n%%EOF` | `415` | R-EVID-01 / R-SEC-02 |
| TC-UNIT-UP-015 | P0 | B | `ValidateAttachment.test_real_pdf_pages_boundaries` | `PDF(1)`、`PDF(30)`、`PDF(31)` | 1 頁與 30 頁通過（suffix `.pdf`）；31 頁 → `415` | R-EVID-01 |

## 3. integration（133）

`integration` 使用真實 SQLite 與單一子系統 HTTP 邊界；`ISO` 每方法 fresh DB，`SCN` 每類別共享 DB。

### 3.1 `tests/integration/test_database.py`（5）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-DB-001 | P0 | M | `Database.test_migration_is_idempotent` | temp DB；`initialise(seed=True)` 後再跑兩次 `seed=False` | users 數量前後一致；不得重複 seed | R-DB-01 |
| TC-INT-DB-002 | P0 | M | `Database.test_legacy_schema_upgrade_preserves_data` | 以 `schema.sql` 建 legacy DB；插入 `Legacy/legacy@example.test/contractor`；跑兩次 `initialise(seed=False)` | `name` 保留 `Legacy`；`cv` 補為 `''`；`event_media` 表存在 | R-DB-01 |
| TC-INT-DB-003 | P0 | DB/S | `Database.test_audit_update_delete_triggers` | seeded DB | `UPDATE audit ...`、`DELETE FROM audit` → 均拋 `sqlite3.IntegrityError` | R-DB-01 / R-SEC-02 |
| TC-INT-DB-004 | P1 | DB | `Database.test_log_appends_to_audit` | seeded DB | `log(db,1,'test_action',2,'fictional detail')` → 新列存在；audit 計數 +1 | R-DB-01 / R-SEC-02 |
| TC-INT-DB-005 | P1 | DB | `Database.test_seed_matches_categories_json` | `categories.json`；seeded DB | 磁碟清單 == `CATEGORIES`；事件分類非空且 ⊆ 合法分類 | R-DB-01 |

### 3.2 `tests/integration/test_auth.py`（28）

`ISO`；`BASE`。每個案例使用獨立 Client 與 fresh DB。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-AUTH-001 | P0 | S/N | `Auth.test_anonymous_dashboard_denied` | 未登入 Client | `GET /dashboard` → `401` | R-AUTH-03 |
| TC-INT-AUTH-002 | P0 | S/N | `Auth.test_public_staff_registration_denied` | `GET /register`；role=`staff` | `POST /register` → `400` | R-AUTH-01 |
| TC-INT-AUTH-003 | P1 | N | `Auth.test_weak_password_denied` | password=`short`；role=`volunteer` | `POST /register` → `400` | R-AUTH-05 |
| TC-INT-AUTH-004 | P0 | F | `Auth.test_volunteer_registration` | 新 email `robin@example.test`；role=`volunteer`；強密碼 | `POST /register` → `303` | R-AUTH-01 |
| TC-INT-AUTH-005 | P0 | S/DB | `Auth.test_registration_major_and_argon2id` | 同上 | DB `major=1`；`password_hash` 前綴 `$argon2id$`；`verify(...)` → `True` | R-AUTH-01 / R-AUTH-05 |
| TC-INT-AUTH-006 | P0 | S | `Auth.test_sql_injection_login_cannot_authenticate` | email=`' OR 1=1 --`；有效測試密碼 | `POST /login` → `401` | R-AUTH-03 / R-SEC-02 |
| TC-INT-AUTH-007 | P1 | S | `Auth.test_wrong_password_logged` | Tim；錯誤密碼兩次 | `[401, 401]`；audit `login_failed` ≥ 2 | R-AUTH-03 / R-SEC-02 |
| TC-INT-AUTH-008 | P0 | F | `Auth.test_actual_login_and_dashboard` | Tim 正確密碼 | login → `303`；`GET /dashboard` → `200` | R-AUTH-02 |
| TC-INT-AUTH-009 | P0 | S | `Auth.test_session_rotates_after_login` | 先 `GET /login` 取得舊 cookie；再登入 | 新 cookie ≠ 舊 cookie | R-AUTH-02 |
| TC-INT-AUTH-010 | P0 | S | `Auth.test_old_anonymous_session_not_authenticated` | 保存登入前 cookie；登入後用舊 cookie | `GET /dashboard` → `401` | R-AUTH-02 |
| TC-INT-AUTH-011 | P1 | S | `Auth.test_cookie_httponly_samesite_local_mode` | `GET /login` 的 `Set-Cookie` | 含 `HttpOnly`、`SameSite=Lax`；不含 `Secure` | R-AUTH-02 |
| TC-INT-AUTH-012 | P0 | S | `Auth.test_missing_csrf_rejected` | Tim 登入；POST 不帶 csrf | `/shifts/1/apply` → `403` | R-AUTH-03 |
| TC-INT-AUTH-013 | P1 | S | `Auth.test_unicode_invalid_csrf_rejected` | csrf=`錯誤` | `403` | R-AUTH-03 |
| TC-INT-AUTH-014 | P0 | S | `Auth.test_cross_origin_rejected` | 有效 csrf；`Origin: https://evil.invalid` | `403` | R-AUTH-03 |
| TC-INT-AUTH-015 | P0 | S | `Auth.test_volunteer_staff_action_denied` | Tim（volunteer）；staff 端點 | `POST /staff/users/4/ban` → `403` | R-AUTH-03 |
| TC-INT-AUTH-016 | P0 | F | `Auth.test_contractor_login` | Jerry | login → `303`；dashboard → `200` | R-AUTH-02 |
| TC-INT-AUTH-017 | P0 | F | `Auth.test_sam_login` | Sam | login → `303`；dashboard → `200` | R-AUTH-02 |
| TC-INT-AUTH-018 | P0 | F | `Auth.test_staff_login` | Alex | login → `303`；dashboard → `200` | R-AUTH-02 |
| TC-INT-AUTH-019 | P1 | S | `Auth.test_idle_session_expiry` | Tim 登入；DB 將 session `touched` 設為 `time.time()-1801` | `GET /dashboard` → `401` | R-AUTH-02 |
| TC-INT-AUTH-020 | P0 | S | `Auth.test_logout_invalidates_session` | Tim 登入 | dashboard `200`；`POST /logout` → `303`；再 dashboard → `401` | R-AUTH-02 |
| TC-INT-AUTH-021 | P0 | S | `Auth.test_login_rate_limit_enforced` | 清空 `limits`；同一 IP／帳號 9 次錯誤登入 | `[401]*8 + [429]` | R-AUTH-04 |
| TC-INT-AUTH-022 | P2 | U | `Auth.test_authenticated_error_never_asks_signin` | Jerry 登入；`GET /missing` | `404`；含 `Back to workspace`；不含 `href="/login"`；含 `<aside>` | R-UI-01 |
| TC-INT-AUTH-023 | P2 | U | `Auth.test_guest_error_is_fullscreen_without_sidebar` | 訪客；`GET /missing` | `404`；含 `guest-error`；不含 `<aside>`／`<header>`；含 `href="/login"` | R-UI-01 |
| TC-INT-AUTH-024 | P1 | DB | `Auth.test_registration_details_are_persisted` | 承包商註冊：`Company Ltd`、`15 Test Road`、`123456` | `303`；DB `organisation_name`、`company_address` 正確 | R-AUTH-01 |
| TC-INT-AUTH-025 | P0 | S | `Auth.test_csrf_and_wrong_role_rejected` | Jerry 登入後 POST volunteer profile；Tim 帶 invalid csrf；Tim GET staff/accounts | 三個請求皆 `403` | R-AUTH-03 |
| TC-INT-AUTH-026 | P2 | U | `Auth.test_registration_page_renders` | 訪客 `GET /register` | `200` | R-AUTH-01 |
| TC-INT-AUTH-027 | P1 | N | `Auth.test_contractor_registration_requires_organisation_fields` | role=`contractor`；缺組織欄位 | `400` | R-AUTH-01 |
| TC-INT-AUTH-028 | P1 | F | `Auth.test_contractor_registration_with_organisation_details_succeeds` | role=`contractor`；補齊組織欄位 | `303` | R-AUTH-01 |

### 3.3 `tests/integration/test_evidence_flow.py`（42）

模組級助手：`evidence_post()`（`MP`、隨機 boundary、固定 `note`／`declaration`）；`evidence_users()` 建立 Robin(id=5, contractor)、Casey(id=6, staff)、Taylor(id=7, contractor)，review 皆 pending。`EvidenceFlow` 使用 `SCN`，其餘使用 `ISO`。

#### 3.3.1 `EvidenceAccess`（4，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVD-001 | P1 | F | `EvidenceAccess.test_contractor_evidence_page` | Robin 登入 | `GET /contractor/evidence` → `200` | R-EVID-01 |
| TC-INT-EVD-002 | P1 | F | `EvidenceAccess.test_staff_evidence_queue` | Alex 登入 | `GET /staff/evidence` → `200` | R-EVID-03 |
| TC-INT-EVD-003 | P0 | S | `EvidenceAccess.test_anonymous_evidence_page_denied` | 訪客 | `GET /contractor/evidence` → `401` | R-EVID-01 / R-AUTH-03 |
| TC-INT-EVD-004 | P0 | S | `EvidenceAccess.test_volunteer_evidence_page_denied` | Tim 登入 | `GET /contractor/evidence` → `403` | R-EVID-01 / R-AUTH-03 |

#### 3.3.2 `EvidenceUploadValidation`（10，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVD-005 | P0 | S | `EvidenceUploadValidation.test_multipart_csrf_rejected` | Robin；`MP`；csrf=`invalid` | `POST /contractor/evidence` → `403` | R-EVID-01 / R-AUTH-03 |
| TC-INT-EVD-006 | P0 | S | `EvidenceUploadValidation.test_multipart_cross_origin_rejected` | Robin；`Origin: https://example.invalid` | `403` | R-EVID-01 / R-AUTH-03 |
| TC-INT-EVD-007 | P1 | N | `EvidenceUploadValidation.test_empty_attachment_rejected` | `sample.png`；空 bytes | `413` | R-EVID-01 |
| TC-INT-EVD-008 | P0 | S | `EvidenceUploadValidation.test_executable_extension_rejected` | `sample.exe`；PNG bytes | `415` | R-EVID-01 / R-SEC-02 |
| TC-INT-EVD-009 | P0 | S | `EvidenceUploadValidation.test_mime_mismatch_rejected` | `sample.png`；MIME `application/pdf` | `415` | R-EVID-01 / R-SEC-02 |
| TC-INT-EVD-010 | P0 | S | `EvidenceUploadValidation.test_fake_png_content_rejected` | `sample.png`；`b'not an image'` | `415` | R-EVID-01 / R-SEC-02 |
| TC-INT-EVD-011 | P0 | S | `EvidenceUploadValidation.test_filename_path_rejected` | `../sample.png` | `400` | R-EVID-01 / R-SEC-02 |
| TC-INT-EVD-012 | P2 | N | `EvidenceUploadValidation.test_empty_description_rejected` | `note=''` | `400` | R-EVID-01 |
| TC-INT-EVD-013 | P0 | B/S | `EvidenceUploadValidation.test_oversize_file_rejected` | PNG bytes 長度 `5*1024*1024+1` | `413` | R-EVID-01 |
| TC-INT-EVD-014 | P0 | S | `EvidenceUploadValidation.test_invalid_requests_leave_no_rows` | 重放上述 9 種無效請求 | `contractor_evidence` 0 列 | R-EVID-01 / R-EVID-04 |

#### 3.3.3 `EvidenceFlow`（28，SCN）

類別起始：Robin、Alex、Casey、Taylor、Tim、訪客登入；`PNG`、`JPEG`、`PDF(1)` 已備。方法依 `test_01`–`test_28` 執行；`test_01` 建立 `row`／`url`／`stored`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVD-015 | P0 | F | `EvidenceFlow.test_01_valid_png_submission` | SCN 起始；Robin；`sample.png` + `PNG` | 提交 → `303`；DB 取得 owner_id=5 的列、id、storage_key、下載 URL | R-EVID-01 |
| TC-INT-EVD-016 | P0 | S | `EvidenceFlow.test_02_random_storage_name` | 依賴 `TC-INT-EVD-015` | `storage_key != 'sample.png'`；長度 > 40 | R-EVID-04 |
| TC-INT-EVD-017 | P0 | DB | `EvidenceFlow.test_03_actual_private_file_saved` | 依賴 `TC-INT-EVD-015` | 私密目錄檔案 bytes == `PNG` | R-EVID-04 |
| TC-INT-EVD-018 | P0 | DB | `EvidenceFlow.test_04_checksum_recorded` | 依賴 `TC-INT-EVD-015` | DB `sha256` == `sha256(PNG)` | R-EVID-04 |
| TC-INT-EVD-019 | P1 | DB | `EvidenceFlow.test_05_active_staff_assignment` | 依賴 `TC-INT-EVD-015` | `reviewer_id == 3`（Alex） | R-EVID-03 |
| TC-INT-EVD-020 | P1 | N | `EvidenceFlow.test_06_duplicate_pending_submission_denied` | Robin 已有 pending 證據 | 再提交 `again.png` → `409` | R-EVID-01 |
| TC-INT-EVD-021 | P1 | N | `EvidenceFlow.test_07_duplicate_submission_leaves_one_file` | 依賴 `TC-INT-EVD-020` | 私密目錄僅 1 個檔案 | R-EVID-04 |
| TC-INT-EVD-022 | P0 | S | `EvidenceFlow.test_08_anonymous_download_denied` | 訪客 | `GET $url` → `401` | R-EVID-02 / R-AUTH-03 |
| TC-INT-EVD-023 | P0 | S | `EvidenceFlow.test_09_volunteer_download_denied` | Tim（volunteer） | `403` | R-EVID-02 / R-AUTH-03 |
| TC-INT-EVD-024 | P0 | S | `EvidenceFlow.test_10_other_contractor_download_denied` | Taylor（其他承包商） | `403` | R-EVID-02 / R-AUTH-03 |
| TC-INT-EVD-025 | P0 | S | `EvidenceFlow.test_11_unassigned_staff_download_denied` | Casey（未指派 staff） | `403` | R-EVID-02 / R-AUTH-03 |
| TC-INT-EVD-026 | P0 | S | `EvidenceFlow.test_12_owner_download_attachment` | Robin；原始 HTTP | `200`；body == `PNG`；`Content-Disposition` 以 `attachment;` 開頭；`Content-Type: application/octet-stream` | R-EVID-02 |
| TC-INT-EVD-027 | P0 | S | `EvidenceFlow.test_13_assigned_staff_download_attachment` | Alex（指派 staff） | 同 `TC-INT-EVD-026` 的三項下載條件 | R-EVID-02 |
| TC-INT-EVD-028 | P0 | S | `EvidenceFlow.test_14_direct_private_storage_url_denied` | 訪客；`/private/evidence/<storage_key>` | `404` | R-EVID-04 / R-SEC-01 |
| TC-INT-EVD-029 | P0 | S | `EvidenceFlow.test_15_unassigned_staff_decision_denied` | Casey；approve | `403` | R-EVID-03 / R-AUTH-03 |
| TC-INT-EVD-030 | P1 | N | `EvidenceFlow.test_16_decision_reason_required` | Alex；approve；reason=`''` | `400` | R-EVID-03 |
| TC-INT-EVD-031 | P0 | ST | `EvidenceFlow.test_17_rejection_recorded` | Alex；reject；reason=`Fictional document is incomplete` | `303` | R-EVID-03 |
| TC-INT-EVD-032 | P0 | DB | `EvidenceFlow.test_18_contractor_rejected_status` | 依賴 `TC-INT-EVD-031` | Robin `users.review == 'rejected'` | R-EVID-03 |
| TC-INT-EVD-033 | P0 | ST | `EvidenceFlow.test_19_pdf_resubmission_after_rejection` | Robin；`registration.pdf` + `PDF(1)` | `303`；記錄 second id | R-EVID-01 / R-EVID-03 |
| TC-INT-EVD-034 | P0 | ST | `EvidenceFlow.test_20_assigned_staff_approval` | Alex；second id；approve | `303` | R-EVID-03 |
| TC-INT-EVD-035 | P0 | DB | `EvidenceFlow.test_21_approval_unlocks_contractor_status` | 依賴 `TC-INT-EVD-034` | Robin `users.review == 'approved'` | R-EVID-03 |
| TC-INT-EVD-036 | P1 | N | `EvidenceFlow.test_22_decision_cannot_repeat` | Alex；再次 approve second id | `409` | R-EVID-03 |
| TC-INT-EVD-037 | P1 | N | `EvidenceFlow.test_23_approved_account_cannot_resubmit` | Robin 已 approved；再提交 | `409` | R-EVID-01 |
| TC-INT-EVD-038 | P1 | S | `EvidenceFlow.test_24_evidence_access_is_audited` | 已下載兩次（owner + assigned staff） | audit `evidence_downloaded` 計數 == 2 | R-EVID-04 |
| TC-INT-EVD-039 | P0 | S | `EvidenceFlow.test_25_private_filename_not_in_audit` | audit dump | 不含 `registration.pdf` | R-EVID-04 / R-SEC-02 |
| TC-INT-EVD-040 | P0 | S | `EvidenceFlow.test_26_fake_pdf_rejected` | Taylor；`fake.pdf`；偽 `%PDF` | `415` | R-EVID-01 / R-SEC-02 |
| TC-INT-EVD-041 | P1 | F | `EvidenceFlow.test_27_jpeg_submission_supported` | Taylor；`record.jpg` + `JPEG` | `303` | R-EVID-01 |
| TC-INT-EVD-042 | P0 | S | `EvidenceFlow.test_28_corrupted_private_file_denied` | 將 stored 檔案改為 `b'changed'`；Robin 下載 | `409` | R-EVID-04 |

### 3.4 `tests/integration/test_events_flow.py`（40）

`EventsFlow` 使用 `ISO`（setUp 清 applications／attendance，新增 other owner）；`EventLifecycle`／`ScheduledPublish` 使用 `SCN`。`future(days)` 以 UTC 產生表單時間。

#### 3.4.1 `EventsFlow`（21，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVT-001 | P0 | ST | `EventsFlow.test_immediate_approval_find_and_details` | event 1 設 pending、publish/details=0；Alex approve | `303`；訪客搜尋 `Riverside Arts Festival` 可見；`/events/1` `200`；Jerry 清單見 `Published` | R-EVENT-01 / R-EVENT-04 |
| TC-INT-EVT-002 | P0 | ST | `EventsFlow.test_details_schedule_blocks_listing_details_and_apply` | event 1 `details_at=now+3600` | 清單隱藏；詳情 `404`；Tim 應徵 `409`；Jerry 見 `Scheduled`；owner preview `200` | R-EVENT-02 |
| TC-INT-EVT-003 | P1 | ST | `EventsFlow.test_listing_schedule_blocks_details` | event 1 `publish_at=now+3600` | 詳情 `404`；清單隱藏 | R-EVENT-02 |
| TC-INT-EVT-004 | P0 | ST | `EventsFlow.test_release_time_passed_opens_both` | event 1 publish/details 皆為過去 | 詳情 `200`；清單可見；Tim 應徵 `303` | R-EVENT-02 / R-EVENT-04 |
| TC-INT-EVT-005 | P2 | U | `EventsFlow.test_staff_tables_have_labels_and_details` | Alex 登入 | `/staff/events` 含 `<thead>`、`View details`、不含 `Approve event</button>`；詳情含 `Safety information`；證據頁含 `Registration number` | R-UI-01 |
| TC-INT-EVT-006 | P1 | F | `EventsFlow.test_undersubscribed_prioritized_over_full_earlier` | event 1 班次改未來、容量 1、由 Sam 佔滿 | 首頁 `City Charity Run` 出現在 `Riverside Arts Festival` 之前 | R-EVENT-04 |
| TC-INT-EVT-007 | P1 | F | `EventsFlow.test_order_uses_nearest_future_not_past_shift` | event 1 最近未來 shift `now+90000`；新增過去 shift；event 2 shift `now+1000` | 首頁 `City Charity Run` 在 `Riverside Arts Festival` 之前（不看過期 shift） | R-EVENT-04 |
| TC-INT-EVT-008 | P1 | F | `EventsFlow.test_four_picture_upload_and_private_access` | Jerry；`MP`；poster + promo1 + promo2 + promo3 | `303`；4 筆 media；owner/staff `200`；guest/volunteer `404`；published 後 guest `200`；詳情含 `/event-media/` | R-EVENT-03 |
| TC-INT-EVT-009 | P1 | ST | `EventsFlow.test_scheduled_image_hidden_until_same_release` | event 1 draft；上傳圖；published + `details_at=now+1000` | 媒體 `404`；`details_at=0` 後 `200` | R-EVENT-02 / R-EVENT-03 |
| TC-INT-EVT-010 | P0 | DB | `EventsFlow.test_invalid_picture_rolls_back_draft_and_files` | `ok.png` + `bad.png`（invalid bytes） | `415`；events 數不變；`event_media` 0；媒體目錄空 | R-EVENT-03 |
| TC-INT-EVT-011 | P0 | DB | `EventsFlow.test_failure_after_file_save_rolls_back_file_and_database` | 建 trigger `break_image` 強制 INSERT abort | `500`；events 數 == 13；媒體目錄空 | R-EVENT-03 |
| TC-INT-EVT-012 | P1 | B/N | `EventsFlow.test_picture_limit_and_pdf_rejection` | event 1 draft；先上傳 4 圖；再上傳第 5 張；PDF | 4 圖 `303`；第 5 張 `400`；media 4 筆；PDF `415` | R-EVENT-03 |
| TC-INT-EVT-013 | P1 | ST | `EventsFlow.test_delete_draft_image_removes_file` | event 1 draft；上傳 1 圖 | 刪除 `303`；檔案不存在；media 0 列 | R-EVENT-03 |
| TC-INT-EVT-014 | P1 | S | `EventsFlow.test_published_images_and_details_immutable` | event 1 published | 上傳媒體 `409`；`GET /events/1/edit` `409`；`POST edit` `409` | R-EVENT-01 / R-EVENT-03 |
| TC-INT-EVT-015 | P0 | S | `EventsFlow.test_banned_owner_hides_event_and_media` | event 1 draft；上傳圖；published；將 Jerry `status='banned'` | 訪客詳情 `404`；媒體 `404`；Alex 詳情見 `Unavailable` | R-EVENT-04 / R-SEC-03 |
| TC-INT-EVT-016 | P1 | B/S | `EventsFlow.test_image_size_limit_and_bad_extension` | 5 MiB+1 PNG；`photo.exe` + PNG bytes | `413`；`415` | R-EVENT-03 |
| TC-INT-EVT-017 | P0 | S | `EventsFlow.test_image_integrity_and_cross_owner_mutation` | event 1 draft；上傳圖；other owner | other preview `403`、edit `403`、delete `403`、media `404`；竄改檔案後 owner 下載 `409` | R-EVENT-03 / R-EVENT-04 |
| TC-INT-EVT-018 | P1 | F | `EventsFlow.test_no_future_shifts_excluded_from_find` | event 1 shifts 改過去 | 首頁隱藏；詳情仍 `200` | R-EVENT-04 |
| TC-INT-EVT-019 | P2 | U | `EventsFlow.test_legacy_external_poster_is_a_link_not_blocked_image` | event 1 `poster_url=https://example.test/poster.jpg` | `200`；含 `Open legacy poster (external)`；不含 `src="https://example.test` | R-EVENT-03 / R-UI-01 |
| TC-INT-EVT-020 | P1 | N | `EventsFlow.test_approve_refuses_expired_or_unverified_event` | event 1 pending；shifts 過去 → approve；再改未來但 owner review=pending → approve | 兩次皆 `409` | R-EVENT-01 |
| TC-INT-EVT-021 | P1 | ST | `EventsFlow.test_edit_draft_and_shift_then_submit` | 上傳新 draft；edit 標題／分類；edit shift；submit | 上傳/edit/shift/submit 皆 `303`；submit 後 edit `409`；Alex 詳情見 `Revised draft` | R-EVENT-01 |

#### 3.4.2 `EventLifecycle`（11，SCN）

類別起始：新增 `owner@example.test`（id=100，contractor，review=pending）、Jerry、Alex、訪客；表單 payload 為未來 12 天。方法依序 `test_01`–`test_11`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVT-022 | P0 | S | `EventLifecycle.test_01_cross_contractor_event_publish_denied` | SCN 起始；owner@example.test | `POST /events/1/submit` → `403` | R-EVENT-01 / R-AUTH-03 |
| TC-INT-EVT-023 | P1 | F | `EventLifecycle.test_02_pending_contractor_can_draft` | 同上；payload | `POST /events` → `303`；記錄 `eid` | R-EVENT-01 |
| TC-INT-EVT-024 | P0 | S | `EventLifecycle.test_03_pending_contractor_cannot_publish` | 依賴 `TC-INT-EVT-023`；owner review=pending | `POST /events/$eid/submit` → `403` | R-EVENT-01 / R-AUTH-03 |
| TC-INT-EVT-025 | P2 | F | `EventLifecycle.test_04_draft_additional_shift` | 依賴 `TC-INT-EVT-023`；payload shift 欄位 | `POST /events/$eid/shifts` → `303` | R-EVENT-01 |
| TC-INT-EVT-026 | P1 | F | `EventLifecycle.test_05_approved_contractor_can_draft` | Jerry（approved） | `POST /events` → `303`；記錄 `approved_eid` | R-EVENT-01 |
| TC-INT-EVT-027 | P1 | ST | `EventLifecycle.test_06_approved_contractor_can_submit_event` | 依賴 `TC-INT-EVT-026` | `POST /events/$approved_eid/submit` → `303` | R-EVENT-01 |
| TC-INT-EVT-028 | P0 | ST | `EventLifecycle.test_07_submitted_event_not_public_before_staff_approval` | 依賴 `TC-INT-EVT-026`、`TC-INT-EVT-027` | 訪客 `GET /events/$approved_eid` → `404` | R-EVENT-01 |
| TC-INT-EVT-029 | P1 | F | `EventLifecycle.test_08_staff_event_approval_queue` | Alex 登入 | `GET /staff/events` → `200` | R-EVENT-01 |
| TC-INT-EVT-030 | P0 | ST | `EventLifecycle.test_09_staff_approves_submitted_event` | 依賴 `TC-INT-EVT-027`；reason | `POST /staff/events/$approved_eid/approve` → `303` | R-EVENT-01 |
| TC-INT-EVT-031 | P0 | F | `EventLifecycle.test_10_approved_event_detail_renders` | 依賴 `TC-INT-EVT-030` | 訪客 `GET /events/$approved_eid` → `200` | R-EVENT-01 |
| TC-INT-EVT-032 | P2 | U | `EventLifecycle.test_11_editor_template_renders` | Jerry 登入 | `GET /events/new` → `200` | R-EVENT-01 / R-UI-01 |

#### 3.4.3 `ScheduledPublish`（8，SCN）

類別起始：Jerry、Alex、訪客；payload `publish_at=future(1)`、`details_at=future(2)`、`poster_url=https://example.test/poster.jpg`、shift `future(5)`／`future(6)`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-EVT-033 | P1 | ST | `ScheduledPublish.test_01_scheduled_event_created` | SCN 起始；scheduled payload | `POST /events` → `303`；記錄 `eid` | R-EVENT-02 |
| TC-INT-EVT-034 | P1 | ST | `ScheduledPublish.test_02_submitted` | 依賴 `TC-INT-EVT-033` | `POST /events/$eid/submit` → `303` | R-EVENT-01 |
| TC-INT-EVT-035 | P0 | ST | `ScheduledPublish.test_03_hidden_before_approval` | 依賴 `TC-INT-EVT-033` | 訪客 `GET /events/$eid` → `404` | R-EVENT-01 |
| TC-INT-EVT-036 | P1 | ST | `ScheduledPublish.test_04_staff_approved` | 依賴 `TC-INT-EVT-034` | `POST /staff/events/$eid/approve` → `303` | R-EVENT-01 |
| TC-INT-EVT-037 | P0 | ST | `ScheduledPublish.test_05_still_hidden_until_release` | 依賴 `TC-INT-EVT-036` | 訪客 `GET /events/$eid` → `404`（核准不等於 release） | R-EVENT-02 |
| TC-INT-EVT-038 | P0 | DB | `ScheduledPublish.test_06_release_window_recorded` | 依賴 `TC-INT-EVT-033` | DB `status='published'`；`details_at > publish_at > now` | R-EVENT-02 |
| TC-INT-EVT-039 | P2 | U | `ScheduledPublish.test_07_home_priority_listing` | 訪客首頁 | 含 `Priority recruitment first`、`priority-event` | R-EVENT-04 / R-UI-01 |
| TC-INT-EVT-040 | P2 | U | `ScheduledPublish.test_08_contractor_dashboard_my_events` | Jerry dashboard | 含 `My events` | R-EVENT-01 / R-UI-01 |

### 3.5 `tests/integration/test_applications_flow.py`（15）

`ApplicationsFlow` 使用 `ISO`（清 applications／attendance，新增 other owner）；`AttendanceFlow` 使用 `SCN`（新增 `owner@example.test` id=100，review=pending）。

#### 3.5.1 `ApplicationsFlow`（4，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-APP-001 | P1 | S/U | `ApplicationsFlow.test_profile_edit_and_owned_application_permission` | Tim；profile `cv='My CV <script>evil</script>'`、skills=`First aid`；Tim 應徵 shift；Jerry 檢視 | profile `303`；Jerry applicant `200`；含 `First aid`、`&lt;script&gt;`；不含 `<script>evil</script>`；other owner／staff／volunteer `403`；guest `401` | R-APPL-03 / R-AUTH-03 / R-SEC-02 |
| TC-INT-APP-002 | P1 | F | `ApplicationsFlow.test_distinct_completed_events_not_multiple_shifts` | 同活動多 shifts 皆 accepted + attendance | applicant 頁含 `1 distinct confirmed completed events`；`confirmed_at=NULL` 後含 `0 distinct confirmed completed events` | R-APPL-02 |
| TC-INT-APP-003 | P1 | ST | `ApplicationsFlow.test_waitlist_status_both_sides_and_promotion` | Tim 應徵；Jerry waitlist | waitlist `303`；owner／volunteer 頁皆 `Waitlisted`；owner 頁無 waitlist action；accept `303`；DB `accepted` | R-APPL-01 |
| TC-INT-APP-004 | P1 | ST | `ApplicationsFlow.test_waitlist_does_not_use_capacity` | shift capacity=1；Tim waitlisted；Sam 應徵 | Sam `303`；Jerry accept Sam `303`；accept Tim `409`；Tim 仍 `waitlisted` | R-APPL-01 |

#### 3.5.2 `AttendanceFlow`（11，SCN）

類別起始：Tim、Jerry、Sam、`owner@example.test` 登入；Tim 已有 9 筆 confirmed completions；event 4 有 Tim 的 accepted application（尚未確認出席）。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-APP-005 | P0 | F | `AttendanceFlow.test_01_volunteer_application` | SCN 起始；Tim；shift 1 | `POST /shifts/1/apply` → `303`；記錄 `aid` | R-APPL-01 |
| TC-INT-APP-006 | P1 | N | `AttendanceFlow.test_02_duplicate_application_rejected` | 依賴 `TC-INT-APP-005` | 再應徵 shift 1 → `409` | R-APPL-01 |
| TC-INT-APP-007 | P0 | ST | `AttendanceFlow.test_03_applicant_acceptance` | 依賴 `TC-INT-APP-005`；Jerry | `POST /applications/$aid/accepted` → `303` | R-APPL-01 |
| TC-INT-APP-008 | P1 | N | `AttendanceFlow.test_04_future_attendance_denied` | 依賴 `TC-INT-APP-007`；shift 尚未結束 | confirm → `409` | R-APPL-02 |
| TC-INT-APP-009 | P0 | S | `AttendanceFlow.test_05_cross_user_withdrawal_denied` | Sam；Tim 的 `aid` | withdraw → `403` | R-APPL-01 / R-AUTH-03 |
| TC-INT-APP-010 | P0 | S | `AttendanceFlow.test_06_cross_contractor_application_action_denied` | other owner；Tim 的 `aid` | confirm → `403` | R-APPL-01 / R-AUTH-03 |
| TC-INT-APP-011 | P1 | F | `AttendanceFlow.test_07_nine_verified_events_initially` | Tim dashboard | `200`；含 `9 / 10 verified completions` | R-APPL-02 |
| TC-INT-APP-012 | P0 | ST | `AttendanceFlow.test_08_attendance_confirmation_awards_senior` | event 4 的 accepted application；Jerry confirm | `303`；Tim dashboard 含 `10 / 10 verified completions · Senior` | R-APPL-02 |
| TC-INT-APP-013 | P1 | N | `AttendanceFlow.test_09_duplicate_attendance_denied` | 依賴 `TC-INT-APP-012`；再次 confirm | `409` | R-APPL-02 |
| TC-INT-APP-014 | P1 | N | `AttendanceFlow.test_10_reversal_requires_reason` | reason=`''`；reverse | `400` | R-APPL-02 |
| TC-INT-APP-015 | P1 | ST | `AttendanceFlow.test_11_reversal_recomputes_senior` | reason=`Fictional correction`；reverse | `303`；Tim dashboard 回到 `9 / 10 verified completions` | R-APPL-02 |

### 3.6 `tests/integration/test_rendering.py`（3，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-INT-RND-001 | P2 | U | `Rendering.test_page_sections_are_not_repeated` | Jerry、Alex、Tim 登入 | `/contractor/events` 不含 `Applicant review &amp; attendance`；`/contractor/applications` 不含 `My events</h2>`；`/staff/accounts` 不含 `Admin action audit log`；`/volunteer/applications` 不含 `Profile summary` | R-UI-01 |
| TC-INT-RND-002 | P1 | U | `Rendering.test_status_css_classes_complete` | 訪客 `GET /static/styles.css` | 含 `.status-pending`、`.status-approved`、`.status-rejected`、`.status-published`、`.status-draft`、`.status-waitlisted`、`.status-withdrawn` | R-UI-01 |
| TC-INT-RND-003 | P2 | U | `Rendering.test_contractor_events_webp_signature` | `static/contractor-events.webp` | bytes 以 `RIFF` 開頭 | R-UI-01 |

## 4. system（17）

`system` 驗證整機 posture、跨子系統主線與併發；使用真實 HTTP server 與 temp DB。

### 4.1 `tests/system/test_security_posture.py`（11，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-SYS-SEC-001 | P0 | S | `Posture.test_search_injection_does_not_damage_db` | 訪客；`/?q=%27%3BDELETE+FROM+users%3B--` | `200`；users 數前後不變 | R-SEC-02 |
| TC-SYS-SEC-002 | P0 | S | `Posture.test_stored_xss_escaped` | 將 Tim `name` 改為 `<script>alert(1)</script>`；Tim dashboard | `200`；含 `&lt;script&gt;alert(1)&lt;/script&gt;`；不含原始 `<script>alert(1)</script>` | R-SEC-02 |
| TC-SYS-SEC-003 | P0 | S | `Posture.test_csp_disallows_scripts` | Tim dashboard | `200`；`Content-Security-Policy` 含 `script-src 'none'` | R-SEC-01 |
| TC-SYS-SEC-004 | P0 | S | `Posture.test_private_db_not_served` | 訪客；`/instance/eventcrew.sqlite3` | `404` | R-SEC-01 |
| TC-SYS-SEC-005 | P0 | S | `Posture.test_private_credentials_not_served` | 訪客；`/instance/DEMO-ACCOUNTS.txt` | `404` | R-SEC-01 |
| TC-SYS-SEC-006 | P0 | S | `Posture.test_source_code_not_served` | 訪客；`/server.py` | `404` | R-SEC-01 |
| TC-SYS-SEC-007 | P0 | S | `Posture.test_static_path_traversal_rejected` | 訪客；`/static/../server.py` | `404` | R-SEC-01 |
| TC-SYS-SEC-008 | P0 | S | `Posture.test_forged_host_rejected` | 訪客；`Host: evil.invalid` | `400` | R-SEC-01 |
| TC-SYS-SEC-009 | P1 | N | `Posture.test_ban_requires_reason` | Alex；ban user 4；reason=`''` | `400` | R-SEC-03 |
| TC-SYS-SEC-010 | P0 | S | `Posture.test_ban_revokes_live_sessions` | Sam 登入；Alex ban user 4；reason 有效 | ban `303`；Sam 下次 dashboard → `401` | R-SEC-03 |
| TC-SYS-SEC-011 | P0 | S | `Posture.test_audit_excludes_passwords_and_raw_session` | Tim 登入；dump audit | 不含測試密碼字串；不含 raw session token | R-SEC-02 |

### 4.2 `tests/system/test_golden_path.py`（5，SCN）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-SYS-GP-001 | P0 | F | `GoldenPath.test_01_public_home_renders_in_english` | SCN 起始；建立訪客 Client | `GET /` → `200` | R-UI-01 |
| TC-SYS-GP-002 | P2 | U | `GoldenPath.test_02_ten_image_categories_present` | 依賴 `TC-SYS-GP-001` 的 `guest.body` | 含 `Corporate &amp; B2B Events`、`Marketing &amp; Experiential Brand Activations` | R-UI-01 |
| TC-SYS-GP-003 | P1 | U | `GoldenPath.test_03_guide_and_css_render` | 訪客 | `/guide` `200`；`/static/styles.css` `200` | R-UI-01 |
| TC-SYS-GP-004 | P1 | U | `GoldenPath.test_04_all_role_nav_links_are_pages` | Jerry、Alex、Tim 登入 | 三個 dashboard `200`；不含 `/dashboard#`；staff 7 條路徑、owner 2 條、volunteer 2 條皆 `200` | R-UI-01 / R-AUTH-03 |
| TC-SYS-GP-005 | P0 | ST | `GoldenPath.test_05_volunteer_growth_spine` | Tim、Jerry；shift event 2 | Tim apply `303`；Jerry accept `303`；shift 改過去；confirm `303`；Tim reputation 頁含 `verified completions` | R-APPL-01 / R-APPL-02 |

### 4.3 `tests/system/test_concurrency.py`（1，ISO）

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-SYS-CON-001 | P0 | C | `Capacity.test_concurrent_last_slot_acceptance` | Tim、Sam 應徵 shift 2；Jerry 的 cookie／csrf；`ThreadPoolExecutor(2)` 同時 accept | 狀態排序後 `[303, 409]`；DB `shift_id=2 AND status='accepted'` 恰 1 筆 | R-APPL-01 |

### 4.4 `tests/system/test_browser.py`（3 methods／38 subTests，SCN + PW）

類別起始以 HTTP 備料：建立 `Layout Probe Event`（poster + promo1）、submit、Alex approve、Tim 應徵；啟動 Chromium，建立 owner／staff／volunteer／guest 四個 context。路由矩陣：guest 3、owner 6、staff 7、volunteer 3，共 19 條；寬度 1366／375，共 38 個 subTests。實際字母序為 `test_layout_matrix` → `test_no_failed_resources` → `test_no_page_script_errors`；後兩者只讀 collector，互不依賴，但都依賴 matrix 先產生流量。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-SYS-BRW-001 | P1 | U | `BrowserLayout.test_layout_matrix` | SCN + PW；類別起始 fixture；`UI` | 每個 subTest：status 符合 200／404；`document.documentElement.scrollWidth <= innerWidth+1`；`h1` 恰 1 個；`aside a[href*="#"]` 0 個；每張 `img` 的 `complete && naturalWidth>0`；失敗截圖 `failure-<role>-<width>.png` | R-UI-02 |
| TC-SYS-BRW-002 | P1 | U | `BrowserLayout.test_no_page_script_errors` | 依賴 `TC-SYS-BRW-001` 在類別中先執行；collector 累積 | `console == []`（全程 0 個 pageerror） | R-UI-02 |
| TC-SYS-BRW-003 | P1 | U | `BrowserLayout.test_no_failed_resources` | 依賴 `TC-SYS-BRW-001`；collector 累積 image／stylesheet／script response | 無 `status >= 400` 的資源 | R-UI-02 |

## 5. acceptance（22）

`acceptance` 使用 Playwright Chromium（`PW`）與 `SCN`；HTTP 只用來備料，斷言一律讀頁面可見文本。三條旅程各自有 `_start_browser()`／`_stop_browser()` 與四個 browser context。

### 5.1 `ContractorOnboarding`（13，SCN + PW）

類別起始：Chromium 啟動；owner context 從 `/register` 建立 `browser.company@example.test`。方法依序 `test_01`–`test_13`。案例中的 `organisation.png` 是 Playwright 的 in-memory 檔名（內容為 `PNG`），不是 repo 內缺失的 `examples/organisation.png`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-ACC-CO-001 | P0 | ST | `ContractorOnboarding.test_01_registration` | UI；role=`contractor`；`Browser Contractor`、`Browser Company`、`1 Test Street`、`123456789`、`browser.company@example.test`、`PASSWORD` | 送出註冊 → URL `**/registration-pending` | R-AUTH-01 |
| TC-ACC-CO-002 | P0 | F | `ContractorOnboarding.test_02_login` | 依賴 `TC-ACC-CO-001` | 新帳號 UI 登入 → `**/dashboard` | R-AUTH-02 |
| TC-ACC-CO-003 | P0 | ST | `ContractorOnboarding.test_03_evidence_upload` | 依賴 `TC-ACC-CO-002`；`organisation.png`（`PNG`）；`Community organisation`、`TEST-001`、`123456789`、虛構 note；勾 declaration | 送出 → URL `**/contractor/evidence` | R-EVID-01 |
| TC-ACC-CO-004 | P0 | F | `ContractorOnboarding.test_04_staff_login` | UI；Alex | 登入 → `**/dashboard` | R-AUTH-02 |
| TC-ACC-CO-005 | P1 | U | `ContractorOnboarding.test_05_staff_sees_details` | 依賴 `TC-ACC-CO-003`、`TC-ACC-CO-004`；佇列 Pending 列 → View details | `main` 文本含 `Browser Company`、`TEST-001` | R-EVID-03 |
| TC-ACC-CO-006 | P0 | ST | `ContractorOnboarding.test_06_rejection` | 依賴 `TC-ACC-CO-005`；reason=`Please supply a clearer document` | 按 Reject；owner 證據頁 `main` 含 `Rejected` | R-EVID-03 |
| TC-ACC-CO-007 | P0 | ST | `ContractorOnboarding.test_07_resubmission` | 依賴 `TC-ACC-CO-006`；重跑證據上傳 UI | 回到 `**/contractor/evidence` | R-EVID-01 / R-EVID-03 |
| TC-ACC-CO-008 | P0 | ST | `ContractorOnboarding.test_08_contractor_approval` | 依賴 `TC-ACC-CO-007`；staff 詳情；reason=`Clear verified fictional evidence` | 按 Approve；owner 證據頁 `main` 含 `Approved` | R-EVID-03 |
| TC-ACC-CO-009 | P0 | ST | `ContractorOnboarding.test_09_create_event` | 依賴 `TC-ACC-CO-008`；`Browser Poster Event`、`Test community hall`、`Workshop`、safety、`Welcome crew`、capacity=1、`future(5)`／`future(5,2h)`、category；poster + promo1 PNG | Save draft → `**/dashboard`；contractor events → Edit details & images；`.media-grid img` 數量 == 2 | R-EVENT-01 / R-EVENT-03 |
| TC-ACC-CO-010 | P1 | F | `ContractorOnboarding.test_10_edit_event` | 依賴 `TC-ACC-CO-009`；title=`Browser Poster Event Revised` | Save changes；`[name=title]` 回讀 == `Browser Poster Event Revised`；`networkidle` | R-EVENT-01 |
| TC-ACC-CO-011 | P0 | ST | `ContractorOnboarding.test_11_submit_event` | 依賴 `TC-ACC-CO-010`；contractor events | Submit for approval → `**/contractor/events`；`main` 含 `Pending` | R-EVENT-01 |
| TC-ACC-CO-012 | P0 | ST | `ContractorOnboarding.test_12_staff_approves_event` | 依賴 `TC-ACC-CO-011`；staff events 列；reason | 詳情 `.media-grid img` == 2；Approve event → `**/staff/events` | R-EVENT-01 / R-EVID-03 |
| TC-ACC-CO-013 | P0 | ST | `ContractorOnboarding.test_13_public_discovery` | 依賴 `TC-ACC-CO-012`；guest；搜尋 `Browser Poster Event Revised` | 點 article 連結；`h1` == 標題；`.media-grid img` == 2；每張圖 `complete && naturalWidth>0` | R-EVENT-04 / R-UI-02 |

### 5.2 `VolunteerGrowth`（7，SCN + PW）

類別起始以 HTTP 建立已核准公開活動 `Volunteer Journey Event`（capacity=1，`future(6)`）；Chromium 啟動。方法依序 `test_01`–`test_07`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-ACC-VG-001 | P0 | F | `VolunteerGrowth.test_01_login` | UI；Tim | 登入 → `**/dashboard` | R-AUTH-02 |
| TC-ACC-VG-002 | P2 | F | `VolunteerGrowth.test_02_save_profile` | Tim；cv=`Volunteer browser CV`、skills、experience | Save profile → `**/dashboard`；`[name=cv]` 回讀一致 | R-APPL-03 |
| TC-ACC-VG-003 | P0 | ST | `VolunteerGrowth.test_03_apply` | 依賴 `TC-ACC-VG-001`；搜尋 `Volunteer Journey Event`；Apply | 回到 `**/dashboard`；`main` 含活動名稱 | R-APPL-01 |
| TC-ACC-VG-004 | P0 | S | `VolunteerGrowth.test_04_owner_sees_applicant` | 依賴 `TC-ACC-VG-003`；Jerry；contractor applications；列 Tim + 活動 | View applicant profile；`main` 含 `Volunteer browser CV`、`First aid` | R-APPL-03 / R-AUTH-03 |
| TC-ACC-VG-005 | P1 | ST | `VolunteerGrowth.test_05_waitlisted_both_sides` | 依賴 `TC-ACC-VG-004`；owner Waitlist | owner `main` 含 `Waitlisted`；volunteer applications 頁 `main` 含 `Waitlisted` | R-APPL-01 |
| TC-ACC-VG-006 | P0 | ST | `VolunteerGrowth.test_06_promotion` | 依賴 `TC-ACC-VG-005`；owner Accept | owner `main` 含 `Accepted`；volunteer 頁 `main` 含 `Accepted` | R-APPL-01 |
| TC-ACC-VG-007 | P0 | ST | `VolunteerGrowth.test_07_capacity_conflict` | 依賴 `TC-ACC-VG-006`；guest context 登入 Sam；搜尋活動；Apply；owner 對 Sam Accept | Apply → `**/dashboard`；owner `h1` == `409`；`a[href="/login"]` 數量 0；go back 後 Sam 列仍 `Pending`（UI 等價，證明無部分變更） | R-APPL-01 / R-UI-01 |

### 5.3 `StaffGovernance`（2，SCN + PW）

類別起始以 HTTP 註冊 `Governance Probe` 承包商並提交證據；Chromium 啟動。方法依序 `test_01`、`test_02`。

| ID | P | 類型 | 自動化方法 | 前置／資料 | 操作 → 期望 | 追溯 |
|---|---|---|---|---|---|---|
| TC-ACC-SG-001 | P0 | ST | `StaffGovernance.test_01_review_queue_decision` | UI；Alex；`/staff/evidence` → View details；reason=`Verified fictional governance fixture` | `main` 含 `Governance Probe`；Approve；`networkidle`；`main` 小寫含 `approved` | R-EVID-03 |
| TC-ACC-SG-002 | P0 | S | `StaffGovernance.test_02_ban_revokes_live_session` | UI；Tim 登入；Alex；`/staff/accounts`；Tim 列；reason=`Fictional governance ban` | 按 `Ban account`、`Confirm ban of Tim`；Tim `goto /dashboard` → `401`；content 含 `href="/login"` | R-SEC-03 / R-AUTH-03 |

## 6. 統計與追溯

### 6.1 方法數

| Suite | 方法數 | 明細 |
|---|---|---|
| unit | 33 | 6 + 12 + 15 |
| integration | 133 | 5 + 28 + 42 + 40 + 15 + 3 |
| system | 17 | 11 + 5 + 1 |
| system-browser | 3 | 1 個 method 展開 38 個 subTests |
| acceptance | 22 | 13 + 7 + 2 |
| **合計** | **208** | 不含 assertions 與 subTests |

### 6.2 需求覆蓋

| 需求 ID | 案例 |
|---|---|
| R-AUTH-01 | `TC-INT-AUTH-002`、`004`、`005`、`024`、`026`、`027`、`028`；`TC-ACC-CO-001` |
| R-AUTH-02 | `TC-INT-AUTH-008`–`011`、`016`–`020`；`TC-ACC-CO-002`、`004`；`TC-ACC-VG-001` |
| R-AUTH-03 | `TC-INT-AUTH-001`、`006`、`007`、`012`–`015`、`025`；`TC-INT-EVD-003`–`006`、`022`–`025`、`029`；`TC-INT-EVT-022`、`024`；`TC-INT-APP-001`、`009`、`010`；`TC-ACC-VG-004`；`TC-ACC-SG-002` |
| R-AUTH-04 | `TC-INT-AUTH-021` |
| R-AUTH-05 | `TC-UNIT-SEC-001`–`012`；`TC-INT-AUTH-003`、`005`、`006` |
| R-EVID-01 | `TC-UNIT-UP-001`–`015`；`TC-INT-EVD-001`、`003`、`005`–`028`、`033`、`037`、`040`、`041`；`TC-ACC-CO-003`、`007` |
| R-EVID-02 | `TC-INT-EVD-022`–`027` |
| R-EVID-03 | `TC-INT-EVD-002`、`019`、`029`–`037`；`TC-ACC-CO-005`、`006`、`008`、`012`；`TC-ACC-SG-001` |
| R-EVID-04 | `TC-UNIT-UP-011`；`TC-INT-EVD-014`、`016`–`018`、`021`、`028`、`038`、`039`、`042` |
| R-EVENT-01 | `TC-UNIT-ER-003`、`004`、`006`；`TC-INT-EVT-001`、`014`、`020`–`040`；`TC-ACC-CO-009`–`012` |
| R-EVENT-02 | `TC-UNIT-ER-001`、`002`、`005`、`006`；`TC-INT-EVT-002`–`004`、`009`、`033`–`038` |
| R-EVENT-03 | `TC-INT-EVT-008`–`017`、`019`；`TC-ACC-CO-009` |
| R-EVENT-04 | `TC-UNIT-ER-004`；`TC-INT-EVT-001`、`004`–`007`、`015`、`017`、`018`；`TC-ACC-CO-013` |
| R-APPL-01 | `TC-INT-APP-003`–`010`；`TC-SYS-CON-001`、`TC-SYS-GP-005`；`TC-ACC-VG-003`、`005`–`007` |
| R-APPL-02 | `TC-INT-APP-002`、`011`–`015`；`TC-SYS-GP-005` |
| R-APPL-03 | `TC-INT-APP-001`；`TC-ACC-VG-002`、`004` |
| R-SEC-01 | `TC-INT-EVD-028`；`TC-SYS-SEC-003`–`008` |
| R-SEC-02 | `TC-UNIT-UP-007`、`008`、`010`、`013`、`014`；`TC-INT-DB-003`、`004`；`TC-INT-AUTH-006`、`007`；`TC-INT-EVD-008`–`011`、`039`、`040`；`TC-SYS-SEC-001`、`002`、`011` |
| R-SEC-03 | `TC-INT-EVT-015`；`TC-SYS-SEC-009`、`010`；`TC-ACC-SG-002` |
| R-UI-01 | `TC-INT-AUTH-022`、`023`；`TC-INT-EVT-005`、`019`、`032`、`039`、`040`；`TC-INT-RND-001`–`003`；`TC-SYS-GP-001`–`004`；`TC-ACC-VG-007` |
| R-UI-02 | `TC-SYS-BRW-001`–`003`；`TC-ACC-CO-013` |
| R-DB-01 | `TC-INT-DB-001`–`005` |

### 6.3 Legacy 對照

170 個 legacy traceability items（59 + 42 + 13 + 33 + 23）已全數對應到四層 test methods；本文件只保留案例 ID 與現存 test method 的一對一對應。

### 6.4 維護檢查

1. `rg -n "def test_" tests/unit tests/integration tests/system tests/acceptance | wc -l` 的總數應為 208。
2. 本文件表格列的 `TC-` ID 數應為 208（不含 §6.2 追溯矩陣的重複引用），且與 `def test_` 名稱一一對應。
3. 新增／刪除案例時，同步更新 §1.3、§6.1、§6.2 與 `TEST-PLAN-zh.md` 的 §3.2、§10。
4. `system-browser` 路由矩陣若增減，更新 38 這個數字與 `TEST-PLAN-zh.md` §3.2。
5. 報告的即時 pass／fail 只看 `test-results/report.md`；不要回寫本文件。
