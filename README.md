# Vehicle Modification Plan（車輛改裝規劃）

本專案用於整理與追蹤各車輛的改裝規劃，以結構化 Markdown 記錄原廠規格、配備、改裝目標、預算、階段時程、各系統細項（輪圈、輪胎、避震、煞車、空力、包膜烤漆、引擎冷卻等）與台灣道路驗車法規。

所有文件採用繁體中文撰寫，費用以新台幣（`NT$`）計價，並支援搭配本機 AI Agent（Antigravity / Claude Code）或 Gemini 網頁版／手機應用程式的「技能（Skills）」協助查詢規格、評估零件相容性與維護規劃文件。

## 收錄車輛

| 車輛 | 檔案 | 改裝狀態 | 最後更新 |
|------|------|----------|----------|
| BMW 3 Series E46 330Ci（前期） | [bmw_e46_330ci.md](./bmw_e46_330ci.md) | 規劃中 | 2026-12-09 |
| BMW 3 Series E36 318is 1993（日規） | [bmw_e36_318is_1993_jp.md](./bmw_e36_318is_1993_jp.md) | 進行中（部分項目已完成） | 2026-11-29 |

## 專案結構

```text
.
├── README.md                                          # 專案說明
├── GEMINI.md                                          # 專案常駐規則（命名、格式、同步規範）
├── CLAUDE.md -> GEMINI.md                             # 供 Claude Code 共用同一份規則
├── .agents/
│   └── skills/
│       └── car-modification-plan/
│           ├── SKILL.md                               # 車輛改裝規劃工作流程與檢查清單
│           ├── resources/
│           │   └── template.md                        # 完整車輛改裝規劃範本
│           └── scripts/
│               ├── wheel_fitment.py                   # 輪圈／輪胎 Fitment 計算器
│               └── vin_decode.py                      # VIN 驗證與基礎規格查詢
├── .claude/
│   └── skills -> ../.agents/skills                    # 供 Claude Code 共用同一個 skill
├── bmw_e46_330ci.md                                   # 個別車輛改裝規劃
├── bmw_e46_330ci.jpeg                                 # 對應外觀模擬圖 / 參考圖
└── bmw_e36_318is_1993_jp.md
```

## 如何使用

### 方式一：搭配本機 AI Agent（Antigravity / Claude Code，推薦）

使用 **Antigravity** 或 **Claude Code** 在本專案目錄下直接對話即可：

- Agent 會自動讀取 [GEMINI.md](./GEMINI.md)（或 [CLAUDE.md](./CLAUDE.md)）中的基本專案規則。
- 當你要求新增車輛、補齊規格或整理改裝細項時，Agent 會自動啟用 `car-modification-plan` skill，依 [template.md](./.agents/skills/car-modification-plan/resources/template.md) 建檔並協助檢查零件相容性與台灣驗車規定。

常見指令範例：
- **新增車輛**：「幫我新增一台 2022 Toyota GR86（6MT）的改裝規劃」
- **追加改裝項目**：「幫 E46 330Ci 的煞車章節加上前四活塞卡鉗方案，並更新總覽與合計」
- **更新進度**：「E36 318is 的輪胎已裝好，改成已完成並補上實際花費」
- **法規與相容性檢查**：「幫我檢查這組 18x8.5J ET35 輪圈配 235/40R18 在 E46 上會不會磨到，以及驗車要注意什麼」（會自動呼叫 `wheel_fitment.py` 精算內外側間隙與外徑誤差）
- **VIN 解碼填表**：「這是我的 17 碼 VIN `...`，幫我查基礎規格並補進檔案」（會呼叫 `vin_decode.py`；若貼上 mdecoder 或選配貼紙內容，也可直接整理進原廠配備表）

### 方式二：匯入到 Gemini 網頁版與手機應用程式（技能 / Skills）

如果你平常用的是 **Gemini 網頁版（[gemini.google.com](https://gemini.google.com)）** 或 **Gemini 手機 App（Android / iOS）**，可以把本專案的 `SKILL.md` 與 `template.md` 匯入到 Gemini 的 **「技能（Skills）」**（原 Gems 功能已升級整合為 Skills）中使用。

#### 事前準備：打包技能壓縮檔（推薦）

將 `SKILL.md` 與 `resources/template.md` 壓縮成 `.zip` 檔，可一次完成匯入（**注意：`SKILL.md` 必須直接位於 `.zip` 根目錄，不要多包一層外層資料夾**）：

```bash
cd .agents/skills/car-modification-plan
zip -r ../../../car-modification-plan.zip SKILL.md resources/template.md
```

*(也可順便加上 `scripts/wheel_fitment.py`，不過單純匯入 `SKILL.md` 與 `resources/template.md` 即可涵蓋完整的規劃流程與範本。)*

#### 在 Gemini 網頁版新增技能

- **方法 A：直接上傳技能包（最快速）**
  1. 前往 [gemini.google.com](https://gemini.google.com)，從左側選單進入 **「自訂（Customize）」→「技能（Skills）」**。
  2. 點擊右上角 **「建立（Create）」→「上傳（Upload）」**。
  3. 選取剛打包好的 `car-modification-plan.zip`。
  4. 確認系統自動解析帶入的名稱、說明與指令無誤後，點擊 **「建立 / 儲存」**。
- **方法 B：手動建立並附加 `template.md`**
  1. 進入 **「自訂」→「技能」→「建立」→「手動建立（Create manually）」**。
  2. 填入名稱（例如 `車輛改裝規劃`）與簡短說明，並將 [.agents/skills/car-modification-plan/SKILL.md](./.agents/skills/car-modification-plan/SKILL.md) 的內容貼到 **指令（Instructions）** 欄位。
  3. 點擊 **「新增檔案（Add files）」**，從本機（或 Google 雲端硬碟）上傳 [.agents/skills/car-modification-plan/resources/template.md](./.agents/skills/car-modification-plan/resources/template.md) 作為參考範本。
  4. 於右側預覽視窗測試確認後，點擊 **「儲存」**。

#### 在 Gemini 手機應用程式（Android / iOS）使用或新增技能

- **帳號自動同步（推薦）**：在 Gemini 網頁版建立並儲存技能後，手機 App 只要登入**同一個 Google 帳號**就會自動同步，不需重複上傳。
- **直接從手機 App 上傳**：
  1. 先將 `car-modification-plan.zip`（或個別的 `SKILL.md`、`template.md`）存到手機的檔案／下載資料夾或 Google 雲端硬碟。
  2. 開啟 Gemini App，點選左上角選單 → **「自訂（Customize）」**（若未直接看到，先點「更多」）→ **「技能（Skills）」**。
  3. 點選 **「建立 / 新增」→「上傳」**，選取 `.zip` 壓縮檔（或手動貼入 `SKILL.md` 並附加 `template.md`），確認解析結果後點擊 **「儲存」**。

#### 在對話中呼叫技能與使用提醒

- **呼叫方式**：在一般對話輸入框輸入 **`@`**（或部分版本為 **`/`**），從跳出的選單點選你的技能後接著輸入需求即可；當提問符合技能說明時，Gemini 也可能會自動套用。
- **與本機 Agent 的差異**：網頁版與手機 App 無法直接讀寫本機 Git 檔案，請在對話中要求 Gemini 輸出完整 Markdown 後自行存成專案根目錄的 `<車型>.md`；此外本機腳本 `vin_decode.py` 需連線外部 API，在網頁／手機環境改由 Gemini 直接查網路公開規格即可。

### 方式三：手動建立與編輯

1. 複製 [.agents/skills/car-modification-plan/resources/template.md](./.agents/skills/car-modification-plan/resources/template.md) 到專案根目錄。
2. 依命名慣例改名為 `<品牌>_<底盤或車型>_<等級>[_<年份>][_<市場>].md`（全小寫底線，例如 `toyota_gr86_2022.md`）。
3. 依序填寫「簡介」、「規格」、「規劃」與「改裝方案」各章節；若有模擬圖或實車照，放於根目錄並以相對路徑嵌入。

## 編輯慣例

- **幣別**：統一使用 `NT$`（例如 `NT$15,000–20,000`）。
- **日期**：統一使用 `YYYY-MM-DD`。
- **項目狀態**：僅使用 `規劃中`、`已訂購`、`施工中`、`已完成`、`取消`。
- **待確認資訊**：未依實車、車檢證或 VIN 確認的數據，以 HTML 註解 `<!-- ... -->` 標註待確認。
- **同步更新**：修改改裝細項後，記得同步更新該車輛檔案的「改裝方案 > 總覽」、底部「合計」以及頂部 `最後更新` 日期。
