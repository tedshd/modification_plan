# Vehicle Modification Plans

本專案用於記錄與規劃各車輛的改裝方案（繁體中文、台灣法規與 NT$ 計價）。

## 專案慣例
- **檔案命名**：小寫底線格式，放於專案根目錄，例如 `bmw_e46_330ci.md`、`bmw_e36_318is_1993_jp.md`；對應圖片放同目錄並以相對路徑嵌入。
- **格式標準**：
  - 幣別統一使用 `NT$`（例如 `NT$15,000–20,000`）。
  - 日期統一使用 `YYYY-MM-DD`。
  - 項目狀態僅使用：`規劃中`、`已訂購`、`施工中`、`已完成`、`取消`。
  - 未依實車確認的數據（色碼、選配、實際車重等）以 HTML 註解 `<!-- ... -->` 標註待確認，不憑空臆測。
- **編輯同步**：修改任何改裝細項時，務必同步更新該檔案的「改裝方案 > 總覽」、合計金額，以及檔案頂部的 `最後更新` 日期。

## Skill 與範本
- 新增車輛改裝規劃、補齊章節、查詢 VIN／整理原廠選配、計算輪圈與輪胎 Fitment（ET、墊片、外徑誤差），或全面檢視規格與驗車法規時，請使用 `car-modification-plan` skill（位於 `.agents/skills/car-modification-plan/SKILL.md`，完整範本位於 `.agents/skills/car-modification-plan/resources/template.md`）。
