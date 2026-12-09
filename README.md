# Vehicle Modification Plan（車輛改裝規劃）

本專案用於整理與追蹤各車輛的改裝規劃，以結構化 Markdown 記錄原廠規格、配備、改裝目標、預算、階段時程、各系統細項（輪圈、輪胎、避震、煞車、空力、包膜烤漆、引擎冷卻等）與台灣道路驗車法規。

所有文件採用繁體中文撰寫，費用以新台幣（`NT$`）計價，並支援搭配 AI Agent（Antigravity / Claude Code）協助查詢規格、評估零件相容性與維護規劃文件。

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

### 方式一：搭配 AI Agent（推薦）

使用 **Antigravity** 或 **Claude Code** 在本專案目錄下直接對話即可：

- Agent 會自動讀取 [GEMINI.md](./GEMINI.md)（或 [CLAUDE.md](./CLAUDE.md)）中的基本專案規則。
- 當你要求新增車輛、補齊規格或整理改裝細項時，Agent 會自動啟用 `car-modification-plan` skill，依 [template.md](./.agents/skills/car-modification-plan/resources/template.md) 建檔並協助檢查零件相容性與台灣驗車規定。

常見指令範例：
- **新增車輛**：「幫我新增一台 2022 Toyota GR86（6MT）的改裝規劃」
- **追加改裝項目**：「幫 E46 330Ci 的煞車章節加上前四活塞卡鉗方案，並更新總覽與合計」
- **更新進度**：「E36 318is 的輪胎已裝好，改成已完成並補上實際花費」
- **法規與相容性檢查**：「幫我檢查這組 18x8.5J ET35 輪圈配 235/40R18 在 E46 上會不會磨到，以及驗車要注意什麼」（會自動呼叫 `wheel_fitment.py` 精算內外側間隙與外徑誤差）
- **VIN 解碼填表**：「這是我的 17 碼 VIN `...`，幫我查基礎規格並補進檔案」（會呼叫 `vin_decode.py`；若貼上 mdecoder 或選配貼紙內容，也可直接整理進原廠配備表）

### 方式二：手動建立與編輯

1. 複製 [.agents/skills/car-modification-plan/resources/template.md](./.agents/skills/car-modification-plan/resources/template.md) 到專案根目錄。
2. 依命名慣例改名為 `<品牌>_<底盤或車型>_<等級>[_<年份>][_<市場>].md`（全小寫底線，例如 `toyota_gr86_2022.md`）。
3. 依序填寫「簡介」、「規格」、「規劃」與「改裝方案」各章節；若有模擬圖或實車照，放於根目錄並以相對路徑嵌入。

## 編輯慣例

- **幣別**：統一使用 `NT$`（例如 `NT$15,000–20,000`）。
- **日期**：統一使用 `YYYY-MM-DD`。
- **項目狀態**：僅使用 `規劃中`、`已訂購`、`施工中`、`已完成`、`取消`。
- **待確認資訊**：未依實車、車檢證或 VIN 確認的數據，以 HTML 註解 `<!-- ... -->` 標註待確認。
- **同步更新**：修改改裝細項後，記得同步更新該車輛檔案的「改裝方案 > 總覽」、底部「合計」以及頂部 `最後更新` 日期。
