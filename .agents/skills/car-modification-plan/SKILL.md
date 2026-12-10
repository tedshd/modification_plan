---
name: car-modification-plan
description: >-
  Creates, expands, or restructures Markdown (.md) vehicle modification plan files in Traditional
  Chinese using the repository template, and provides helper scripts for wheel/tire fitment
  calculation (ET/offset, spacers, inner/outer clearance, tire diameter and speedometer error) and
  17-character VIN decoding. Use when adding a new car's modification plan, decoding a VIN or OEM
  option list, calculating or comparing wheel/tire/spacer specs, updating modification items
  (suspension, wheels, tires, brakes, aero, wrap/paint, engine, etc.), or auditing an existing
  plan for consistency and Taiwan road inspection compliance.
---

# Vehicle Modification Plan Workflow

Follow this workflow when creating a new vehicle modification plan or making structural updates to an existing one.

## Reference Template & Helper Scripts

- Read [template.md](./resources/template.md) before creating a new vehicle file or adding missing sections to an existing file. Preserve the exact section hierarchy and table schemas from the template.
- Use [wheel_fitment.py](./scripts/wheel_fitment.py) whenever comparing or recommending wheel/tire/spacer setups instead of calculating ET, clearance, or rolling diameter mentally:
  ```bash
  python3 .agents/skills/car-modification-plan/scripts/wheel_fitment.py \
    --stock-wheel "17x8J ET47" --stock-tire "225/45R17" \
    --new-wheel "18x8.5J ET35" --new-tire "235/40R18" --new-spacer 0
  ```
  For staggered setups, run once for the front axle and once for the rear axle.
- Use [vin_decode.py](./scripts/vin_decode.py) when the user provides a 17-character VIN to validate it and query basic factory specs (via the free NHTSA vPIC API, or `--offline` for local structure checks only):
  ```bash
  python3 .agents/skills/car-modification-plan/scripts/vin_decode.py <17_CHAR_VIN>
  ```
  - Public VIN APIs do not return detailed market-specific option codes (e.g., BMW S-codes or exact paint codes). If the user pastes output from a VIN decoder site (such as mdecoder) or an option sticker, parse those codes directly into `規格` and `規格 > 原廠配備` (`選配（Option）` and matching category rows) and update `配備來源`.
  - Short domestic chassis codes (e.g., JDM 1990s chassis numbers) are not 17-character ISO VINs; note them under `配備來源` and rely on registration papers / option stickers.

## Steps

### 1. Create or Locate the Markdown Plan File
- **Output format**: Always create or update the modification plan directly as a **Markdown (`.md`) file** (GitHub Flavored Markdown with the template's heading hierarchy, Markdown tables, and inline HTML comments `<!-- ... -->`) in the repository root — do not only output the plan in chat unless the user explicitly asks to discuss before writing a file.
- Naming convention: `<brand>_<chassis_or_model>_<trim>[_<year>][_<market>].md`, lowercase with underscores (e.g., `bmw_e46_330ci.md`, `bmw_e36_318is_1993_jp.md`).
- Store vehicle `.md` files in the repository root alongside any associated reference or mockup images (e.g., `bmw_e46_330ci.jpeg`), embedding images via relative Markdown links (`![...](./image.jpeg)`).
- If creating a new file, start from [template.md](./resources/template.md) and replace `<品牌> <車型> <年份>` in the title.

### 2. Populate Factory Specs & Background
- Fill in `簡介`（車輛型號、歷史）and `規格`（原廠規格表、原廠配備）.
- **Verification requirement for `規格` and `原廠配備`**：
  - Do **not** rely on memory alone for `規格` or `規格 > 原廠配備`. Actively verify specifications and standard/optional equipment via **official documentation or web search** (e.g., OEM brochures/spec sheets, official press releases, OEM parts catalogs such as RealOEM, VIN decoding via `vin_decode.py`, or authoritative automotive specification references).
  - Match the exact **market, model year, and facelift/LCI version**（例如：台灣總代理／歐規／美規／日規、前期 vs 後期）, and note regional or standard differences (e.g., DIN vs EU curb weight, PS vs hp) in inline HTML comments when sources vary.
  - Record the data sources under `配備來源`（例如：原廠型錄、官方規格表、VIN 解碼、網路公開規格資料）so the entries remain traceable.
- If exact vehicle-specific details (e.g., color code, factory wheel width/ET, actual factory options, exact curb weight on registration) cannot be confirmed from official sources or depend on the individual car, note the uncertainty in an inline HTML comment (`<!-- ...請依實車/車檢證確認 -->`) rather than guessing.
- Keep helpful template HTML comments on empty fields so the owner knows what to fill in later.

### 3. Add or Update Modification Sections
- Place each item in its designated section (e.g., body panels in `車體`, splitters/diffusers in `空力套件`, wings in `尾翼`, intercoolers/oil coolers in `冷卻系統`, strut bars/braces in `車體強化`).
- **Emphasize that budget and wheel fitment figures are estimates (以實際情況為主)**：
  - **預算與費用（`規劃 > 預算`、`階段與時程`、`改裝方案 > 總覽` 及各細項）**：所有金額均須明確標示為**評估值／參考區間**，實際花費受零件報價、匯率運費、拆裝工時與實車狀況影響，需以店家實際報價與成交金額為主。
  - **輪圈規格與 Fitment（`改裝方案 > 輪圈規格`、`輪胎` 及 `wheel_fitment.py` 結果）**：所有透過公式計算的 ET、內外側間隙、墊片厚度與外徑變化均須明確標示為**理論評估值**，實際安裝仍受輪圈爪型（卡鉗間隙 X-factor）、各廠牌輪胎實測斷面寬度、降低車高與外傾角（Camber）影響，訂購與安裝前務必以實車量測、卡鉗版型比對或實裝確認為主。
- Check cross-system compatibility when proposing or recording parts:
  - **輪圈 × 輪胎 × 煞車 × 避震**：PCD、CB（是否需中心環）、ET 與輪拱間隙、外徑變化、卡鉗間隙。
  - **動力 × 傳動 × 冷卻**：引擎升級後離合器／變速箱承受度與散熱需求。
  - **外觀／空力 × 驗車**：前後下壓力平衡與離地高度。
- Flag items affecting Taiwan inspection / registration in `規劃 > 法規與驗車`（例如：改色變更登記、尾翼尺寸與銳角、排氣音量、車寬／車高變動、燈具光型）。

### 4. Synchronize Summary & Metadata
Before finishing any edit to a vehicle plan, verify:
1. **`改裝方案 > 總覽`**：每一項有改動的類別皆同步更新「現況」、「改裝後」、「預估費用」與「狀態」，並重新核對底部「合計」。
2. **狀態值一致**：僅使用規範狀態：`規劃中`、`已訂購`、`施工中`、`已完成`、`取消`。
3. **`原廠配備 > 改裝後處置`**：若改裝取代了原廠件，順手同步該列處置方式。
4. **檔案標頭**：更新 `> 最後更新：YYYY-MM-DD`，並視各項目進度調整 `> 改裝狀態：...`。
