#!/usr/bin/env python3
"""Wheel and tire fitment calculator for vehicle modification planning.

Computes inner clearance change, outer poke change, effective offset (with spacers),
overall tire diameter difference, ride height change, speedometer error, and
tire-width to rim-width suitability.

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from typing import Optional

MM_PER_INCH = 25.4

# Approximate ETRTO / industry-standard tire section width (mm) ranges per rim width (inches).
# Tuple: (min_mm, ideal_min_mm, ideal_max_mm, max_mm)
RIM_WIDTH_TIRE_RANGE_MM: dict[float, tuple[int, int, int, int]] = {
    5.0: (155, 165, 175, 185),
    5.5: (165, 175, 185, 195),
    6.0: (175, 185, 195, 205),
    6.5: (185, 195, 205, 215),
    7.0: (195, 205, 215, 225),
    7.5: (205, 215, 225, 235),
    8.0: (215, 225, 235, 245),
    8.5: (225, 235, 245, 255),
    9.0: (235, 245, 255, 265),
    9.5: (245, 255, 265, 275),
    10.0: (255, 265, 275, 285),
    10.5: (265, 275, 285, 295),
    11.0: (275, 285, 295, 305),
    11.5: (285, 295, 305, 315),
    12.0: (295, 305, 315, 325),
}

WHEEL_RE = re.compile(
    r"""
    ^\s*
    (?P<dia>\d+(?:\.\d+)?)          # Rim diameter in inches, e.g. 17 or 18
    \s*[xX×]\s*
    (?P<width>\d+(?:\.\d+)?)        # Rim width in inches, e.g. 8 or 8.5
    \s*[jJ]?\s*
    (?:(?:ET|et|\+)\s*(?P<et>[+-]?\d+(?:\.\d+)?)|(?P<et_neg>-\d+(?:\.\d+)?))
    \s*$
    """,
    re.VERBOSE,
)

TIRE_RE = re.compile(
    r"""
    ^\s*
    (?P<width>\d{3})                # Section width in mm, e.g. 225
    \s*/\s*
    (?P<aspect>\d{2})               # Aspect ratio %, e.g. 45
    \s*(?:Z?R|r|-)\s*
    (?P<dia>\d+(?:\.\d+)?)          # Rim diameter in inches, e.g. 17
    (?:\s+\d{2,3}[A-Za-z]{1,2})?    # Optional load/speed index, e.g. 91W
    \s*$
    """,
    re.VERBOSE,
)


@dataclass
class WheelSpec:
    diameter_in: float
    width_in: float
    et_mm: float
    spacer_mm: float = 0.0

    @property
    def width_mm(self) -> float:
        return self.width_in * MM_PER_INCH

    @property
    def effective_et_mm(self) -> float:
        # Positive spacer pushes the wheel outward, reducing effective ET.
        return self.et_mm - self.spacer_mm

    @property
    def inner_from_hub_mm(self) -> float:
        # Distance from hub mounting face inward toward suspension/strut.
        return (self.width_mm / 2.0) + self.effective_et_mm

    @property
    def outer_from_hub_mm(self) -> float:
        # Distance from hub mounting face outward toward fender.
        return (self.width_mm / 2.0) - self.effective_et_mm

    def label(self) -> str:
        dia_s = f"{self.diameter_in:g}"
        w_s = f"{self.width_in:g}"
        et_s = f"{self.et_mm:g}"
        base = f"{dia_s}x{w_s}J ET{et_s}"
        if self.spacer_mm:
            eff_s = f"{self.effective_et_mm:g}"
            base += f" + 墊片 {self.spacer_mm:g}mm（等效 ET{eff_s}）"
        return base


@dataclass
class TireSpec:
    width_mm: int
    aspect_ratio: int
    rim_diameter_in: float

    @property
    def sidewall_mm(self) -> float:
        return self.width_mm * (self.aspect_ratio / 100.0)

    @property
    def diameter_mm(self) -> float:
        return (self.rim_diameter_in * MM_PER_INCH) + (2.0 * self.sidewall_mm)

    @property
    def circumference_mm(self) -> float:
        return math.pi * self.diameter_mm

    def label(self) -> str:
        return f"{self.width_mm}/{self.aspect_ratio}R{self.rim_diameter_in:g}"


def parse_wheel(text: str, spacer_mm: float = 0.0) -> WheelSpec:
    m = WHEEL_RE.match(text)
    if not m:
        raise ValueError(
            f"無法解析輪圈規格：{text!r}（範例格式：'17x8J ET47'、'18x8.5+35'、'17x9J -10'）"
        )
    et_str = m.group("et") if m.group("et") is not None else m.group("et_neg")
    return WheelSpec(
        diameter_in=float(m.group("dia")),
        width_in=float(m.group("width")),
        et_mm=float(et_str),
        spacer_mm=spacer_mm,
    )


def parse_tire(text: str) -> TireSpec:
    m = TIRE_RE.match(text)
    if not m:
        raise ValueError(
            f"無法解析輪胎規格：{text!r}（範例格式：'225/45R17'、'245/40ZR18'）"
        )
    return TireSpec(
        width_mm=int(m.group("width")),
        aspect_ratio=int(m.group("aspect")),
        rim_diameter_in=float(m.group("dia")),
    )


def check_tire_on_wheel(wheel: WheelSpec, tire: TireSpec) -> tuple[str, Optional[str]]:
    """Return (status_text, warning_or_none) for tire/wheel pairing."""
    if not math.isclose(wheel.diameter_in, tire.rim_diameter_in, abs_tol=1e-6):
        msg = (
            f"輪胎尺寸（R{tire.rim_diameter_in:g}）與輪圈直徑（{wheel.diameter_in:g} 吋）不符，無法安裝"
        )
        return "直徑不符", msg

    # Snap width to nearest 0.5J for range lookup
    rounded = round(wheel.width_in * 2) / 2
    rng = RIM_WIDTH_TIRE_RANGE_MM.get(rounded)
    if not rng:
        return "超出常見 J 值對照範圍（請人工確認）", None

    min_w, ideal_min, ideal_max, max_w = rng
    w = tire.width_mm
    if ideal_min <= w <= ideal_max:
        return f"理想適配（{rounded:g}J 建議 {ideal_min}–{ideal_max} mm）", None
    if min_w <= w < ideal_min:
        return (
            f"偏窄／微拉胎（{rounded:g}J 允許 {min_w}–{max_w} mm，理想 {ideal_min}–{ideal_max} mm）",
            f"{wheel.width_in:g}J 配 {w} mm 胎寬偏窄，胎壁略拉且輪圈框邊較易刮傷",
        )
    if ideal_max < w <= max_w:
        return (
            f"偏寬／微胖胎（{rounded:g}J 允許 {min_w}–{max_w} mm，理想 {ideal_min}–{ideal_max} mm）",
            None,
        )
    if w < min_w:
        return (
            f"過窄／明顯拉胎（{rounded:g}J 最低建議 {min_w} mm）",
            f"{wheel.width_in:g}J 配 {w} mm 低於一般建議下限（{min_w} mm），屬拉胎配置，須注意安全與胎圈氣密",
        )
    return (
        f"過寬（{rounded:g}J 最高建議 {max_w} mm）",
        f"{wheel.width_in:g}J 配 {w} mm 超過一般建議上限（{max_w} mm），胎壁支撐性較差且易異常磨耗",
    )


def analyze(
    stock_wheel: Optional[WheelSpec],
    stock_tire: Optional[TireSpec],
    new_wheel: Optional[WheelSpec],
    new_tire: Optional[TireSpec],
) -> dict:
    warnings: list[str] = []
    result: dict = {
        "stock": {},
        "new": {},
        "wheel_diff": None,
        "tire_diff": None,
        "warnings": warnings,
    }

    if stock_wheel:
        result["stock"]["wheel"] = {
            **asdict(stock_wheel),
            "label": stock_wheel.label(),
            "width_mm": round(stock_wheel.width_mm, 2),
            "effective_et_mm": round(stock_wheel.effective_et_mm, 2),
            "inner_from_hub_mm": round(stock_wheel.inner_from_hub_mm, 2),
            "outer_from_hub_mm": round(stock_wheel.outer_from_hub_mm, 2),
        }
    if stock_tire:
        result["stock"]["tire"] = {
            **asdict(stock_tire),
            "label": stock_tire.label(),
            "sidewall_mm": round(stock_tire.sidewall_mm, 2),
            "diameter_mm": round(stock_tire.diameter_mm, 2),
            "circumference_mm": round(stock_tire.circumference_mm, 2),
        }
    if stock_wheel and stock_tire:
        fit_status, warn = check_tire_on_wheel(stock_wheel, stock_tire)
        result["stock"]["pairing"] = fit_status
        if warn:
            warnings.append(f"原廠組合：{warn}")

    if new_wheel:
        result["new"]["wheel"] = {
            **asdict(new_wheel),
            "label": new_wheel.label(),
            "width_mm": round(new_wheel.width_mm, 2),
            "effective_et_mm": round(new_wheel.effective_et_mm, 2),
            "inner_from_hub_mm": round(new_wheel.inner_from_hub_mm, 2),
            "outer_from_hub_mm": round(new_wheel.outer_from_hub_mm, 2),
        }
    if new_tire:
        result["new"]["tire"] = {
            **asdict(new_tire),
            "label": new_tire.label(),
            "sidewall_mm": round(new_tire.sidewall_mm, 2),
            "diameter_mm": round(new_tire.diameter_mm, 2),
            "circumference_mm": round(new_tire.circumference_mm, 2),
        }
    if new_wheel and new_tire:
        fit_status, warn = check_tire_on_wheel(new_wheel, new_tire)
        result["new"]["pairing"] = fit_status
        if warn:
            warnings.append(f"改裝組合：{warn}")

    if stock_wheel and new_wheel:
        # Positive inner_clearance_change_mm = more room away from strut/suspension
        inner_clearance_change = round(
            stock_wheel.inner_from_hub_mm - new_wheel.inner_from_hub_mm, 1
        )
        # Positive outer_poke_change_mm = pokes further outward toward fender
        outer_poke_change = round(
            new_wheel.outer_from_hub_mm - stock_wheel.outer_from_hub_mm, 1
        )
        result["wheel_diff"] = {
            "inner_clearance_change_mm": inner_clearance_change,
            "outer_poke_change_mm": outer_poke_change,
            "effective_et_diff_mm": round(
                new_wheel.effective_et_mm - stock_wheel.effective_et_mm, 1
            ),
            "width_diff_mm": round(new_wheel.width_mm - stock_wheel.width_mm, 1),
        }
        if inner_clearance_change < -5.0:
            warnings.append(
                f"輪圈內側往避震／懸吊方向深入 {abs(inner_clearance_change):.1f} mm，請確認避震筒、彈簧座與內龜板間隙"
            )
        if outer_poke_change > 15.0:
            warnings.append(
                f"輪圈外側往葉子板方向外推 {outer_poke_change:.1f} mm，請確認是否磨葉子板或超出車身（台灣驗車輪胎／輪圈不可凸出葉子板）"
            )
        if new_wheel.spacer_mm > 0:
            warnings.append(
                f"使用 {new_wheel.spacer_mm:g} mm 墊片，請確認是否需要加長輪圈螺絲（或轉換座）以及中心定位凸緣（Hub-centric）"
            )

    if stock_tire and new_tire:
        d_diff = new_tire.diameter_mm - stock_tire.diameter_mm
        d_pct = (d_diff / stock_tire.diameter_mm) * 100.0
        ride_height_change = d_diff / 2.0
        actual_at_100 = 100.0 * (new_tire.diameter_mm / stock_tire.diameter_mm)
        result["tire_diff"] = {
            "diameter_diff_mm": round(d_diff, 2),
            "diameter_diff_pct": round(d_pct, 2),
            "sidewall_diff_mm": round(new_tire.sidewall_mm - stock_tire.sidewall_mm, 2),
            "ride_height_change_mm": round(ride_height_change, 2),
            "actual_speed_at_100_kmh": round(actual_at_100, 2),
        }
        if abs(d_pct) > 3.0:
            warnings.append(
                f"輪胎外徑變化達 {d_pct:+.2f}%（超過一般建議 ±3%），可能明顯影響時速表誤差、加速齒比與 ABS / DSC 判讀"
            )

    return result


def format_report(data: dict) -> str:
    lines: list[str] = ["## 輪圈／輪胎 Fitment 計算結果"]

    if data["stock"]:
        s = data["stock"]
        lines.append("")
        lines.append("### 原廠基準")
        if "wheel" in s:
            w = s["wheel"]
            lines.append(
                f"- 輪圈：{w['label']}（總寬 {w['width_mm']:.1f} mm，內側 {w['inner_from_hub_mm']:.1f} mm／外側 {w['outer_from_hub_mm']:.1f} mm）"
            )
        if "tire" in s:
            t = s["tire"]
            lines.append(
                f"- 輪胎：{t['label']}（胎壁 {t['sidewall_mm']:.1f} mm，外徑 {t['diameter_mm']:.1f} mm，周長 {t['circumference_mm']:.1f} mm）"
            )
        if "pairing" in s:
            lines.append(f"- 胎框適配：{s['pairing']}")

    if data["new"]:
        n = data["new"]
        lines.append("")
        lines.append("### 改裝規格")
        if "wheel" in n:
            w = n["wheel"]
            lines.append(
                f"- 輪圈：{w['label']}（總寬 {w['width_mm']:.1f} mm，內側 {w['inner_from_hub_mm']:.1f} mm／外側 {w['outer_from_hub_mm']:.1f} mm）"
            )
        if "tire" in n:
            t = n["tire"]
            lines.append(
                f"- 輪胎：{t['label']}（胎壁 {t['sidewall_mm']:.1f} mm，外徑 {t['diameter_mm']:.1f} mm，周長 {t['circumference_mm']:.1f} mm）"
            )
        if "pairing" in n:
            lines.append(f"- 胎框適配：{n['pairing']}")

    if data["wheel_diff"] or data["tire_diff"]:
        lines.append("")
        lines.append("### 變化比較（改裝 vs 原廠）")
        if data["wheel_diff"]:
            wd = data["wheel_diff"]
            inner = wd["inner_clearance_change_mm"]
            outer = wd["outer_poke_change_mm"]
            if inner > 0:
                inner_desc = f"內側間隙增加 {inner:.1f} mm（遠離避震筒）"
            elif inner < 0:
                inner_desc = f"內側間隙減少 {abs(inner):.1f} mm（更靠近避震筒）"
            else:
                inner_desc = "內側位置不變（0.0 mm）"

            if outer > 0:
                outer_desc = f"外側外推 {outer:.1f} mm（更靠葉子板）"
            elif outer < 0:
                outer_desc = f"外側內縮 {abs(outer):.1f} mm（更縮進輪拱）"
            else:
                outer_desc = "外側位置不變（0.0 mm）"

            lines.append(f"- 輪圈內側：{inner_desc}")
            lines.append(f"- 輪圈外側：{outer_desc}")
            lines.append(f"- 等效 ET 變化：{wd['effective_et_diff_mm']:+.1f} mm")

        if data["tire_diff"]:
            td = data["tire_diff"]
            lines.append(
                f"- 輪胎外徑變化：{td['diameter_diff_mm']:+.1f} mm（{td['diameter_diff_pct']:+.2f}%）"
            )
            lines.append(f"- 胎壁高度變化：{td['sidewall_diff_mm']:+.1f} mm")
            lines.append(f"- 車高變化：{td['ride_height_change_mm']:+.1f} mm")
            lines.append(
                f"- 時速表誤差：表速 100 km/h 時實際約 {td['actual_speed_at_100_kmh']:.1f} km/h"
            )

    if data["warnings"]:
        lines.append("")
        lines.append("### 注意事項")
        for w in data["warnings"]:
            lines.append(f"- {w}")

    lines.append("")
    lines.append(
        "> 備註：以上數據為名義尺寸之理論評估值，實際安裝受輪圈爪型（卡鉗間隙）、各廠牌輪胎實測斷面寬度、車高與外傾角（Camber）影響，下單與施工前請以實車量測或試裝為主。"
    )

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="計算原廠與改裝輪圈／輪胎 Fitment 差異（ET、內外側間隙、外徑誤差、胎框適配）。"
    )
    parser.add_argument("--stock-wheel", help="原廠輪圈規格，例如 '17x8J ET47'")
    parser.add_argument("--stock-tire", help="原廠輪胎規格，例如 '225/45R17'")
    parser.add_argument(
        "--stock-spacer", type=float, default=0.0, help="原廠側墊片厚度（mm，預設 0）"
    )
    parser.add_argument("--new-wheel", help="改裝輪圈規格，例如 '18x8.5J ET35'")
    parser.add_argument("--new-tire", help="改裝輪胎規格，例如 '235/40R18'")
    parser.add_argument(
        "--new-spacer", type=float, default=0.0, help="改裝側墊片厚度（mm，預設 0）"
    )
    parser.add_argument("--json", action="store_true", help="輸出 JSON 格式")

    args = parser.parse_args()
    if not any([args.stock_wheel, args.stock_tire, args.new_wheel, args.new_tire]):
        parser.print_help()
        return 2

    try:
        sw = parse_wheel(args.stock_wheel, args.stock_spacer) if args.stock_wheel else None
        st = parse_tire(args.stock_tire) if args.stock_tire else None
        nw = parse_wheel(args.new_wheel, args.new_spacer) if args.new_wheel else None
        nt = parse_tire(args.new_tire) if args.new_tire else None
    except ValueError as exc:
        print(f"錯誤：{exc}", file=sys.stderr)
        return 1

    data = analyze(sw, st, nw, nt)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
