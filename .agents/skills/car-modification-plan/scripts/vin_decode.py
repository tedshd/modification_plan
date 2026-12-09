#!/usr/bin/env python3
"""VIN validator and basic specification decoder.

Performs offline ISO 3779 VIN validation/decoding and optionally queries the free
NHTSA vPIC API for basic factory specifications (brand, model, year, engine, etc.).

Note: Detailed market-specific OEM option codes (e.g., BMW S-codes, exact paint
codes) are generally not available from public free APIs; obtain them from the
vehicle option sticker or an OEM decoder and paste them into the plan.

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional

VIN_ALLOWED_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")

# ISO 3779 / North American check-digit transliteration map
TRANSLITERATION: dict[str, int] = {
    **{str(i): i for i in range(10)},
    "A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7, "H": 8,
    "J": 1, "K": 2, "L": 3, "M": 4, "N": 5, "P": 7, "R": 9,
    "S": 2, "T": 3, "U": 4, "V": 5, "W": 6, "X": 7, "Y": 8, "Z": 9,
}
CHECK_WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]

# Model year code (10th character) cycles every 30 years
YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"

# Common WMI (first 3 chars) lookup for quick offline hints
COMMON_WMI: dict[str, str] = {
    "WBA": "BMW AG（德國）",
    "WBS": "BMW M GmbH（德國）",
    "WBX": "BMW（X 系列）",
    "WBY": "BMW i（電動車）",
    "WDB": "Mercedes-Benz（德國）",
    "WDD": "Mercedes-Benz（德國）",
    "W1K": "Mercedes-Benz（德國）",
    "WAU": "Audi（德國）",
    "WUA": "Audi Sport（德國）",
    "WVW": "Volkswagen（德國）",
    "WP0": "Porsche 跑車（德國）",
    "WP1": "Porsche SUV（德國）",
    "JTD": "Toyota（日本）",
    "JTE": "Toyota（日本）",
    "JTK": "Toyota（日本）",
    "JTH": "Lexus（日本）",
    "JHM": "Honda（日本）",
    "JM1": "Mazda（日本）",
    "JMZ": "Mazda（日本）",
    "JN1": "Nissan（日本）",
    "JF1": "Subaru（日本）",
    "JF2": "Subaru（日本）",
    "JA3": "Mitsubishi（日本）",
    "ZFF": "Ferrari（義大利）",
    "ZHW": "Lamborghini（義大利）",
    "ZAR": "Alfa Romeo（義大利）",
    "1FA": "Ford（美國）",
    "1G1": "Chevrolet（美國）",
    "5YJ": "Tesla（美國）",
    "KMH": "Hyundai（韓國）",
    "KNA": "Kia（韓國）",
}

REGION_MAP: dict[str, str] = {
    "A": "非洲", "B": "非洲", "C": "非洲", "D": "非洲", "E": "非洲", "F": "非洲", "G": "非洲", "H": "非洲",
    "J": "亞洲（日本）", "K": "亞洲（韓國）", "L": "亞洲（中國）", "M": "亞洲", "N": "亞洲", "P": "亞洲", "R": "亞洲（含台灣）",
    "S": "歐洲（英國／德國／波蘭等）", "T": "歐洲", "U": "歐洲", "V": "歐洲", "W": "歐洲（德國）", "X": "歐洲", "Y": "歐洲", "Z": "歐洲（義大利等）",
    "1": "北美洲（美國）", "4": "北美洲（美國）", "5": "北美洲（美國）",
    "2": "北美洲（加拿大）", "3": "北美洲（墨西哥）",
    "6": "大洋洲（澳洲）", "7": "大洋洲（紐西蘭）",
    "8": "南美洲", "9": "南美洲",
}

NHTSA_FIELDS: list[tuple[str, str]] = [
    ("Make", "品牌"),
    ("Manufacturer", "製造廠"),
    ("Model", "車型"),
    ("ModelYear", "年式"),
    ("Series", "車系"),
    ("Trim", "等級（Trim）"),
    ("BodyClass", "車身形式"),
    ("Doors", "車門數"),
    ("EngineModel", "引擎型號"),
    ("EngineConfiguration", "引擎配置"),
    ("EngineCylinders", "汽缸數"),
    ("DisplacementCC", "排氣量 (cc)"),
    ("DisplacementL", "排氣量 (L)"),
    ("EngineHP", "馬力 (HP)"),
    ("FuelTypePrimary", "燃料"),
    ("DriveType", "驅動方式"),
    ("TransmissionStyle", "變速箱形式"),
    ("TransmissionSpeeds", "變速箱檔位"),
    ("PlantCountry", "組裝國家"),
    ("PlantCity", "組裝城市"),
]


def verify_check_digit(vin: str) -> tuple[bool, str, str]:
    total = sum(TRANSLITERATION[ch] * CHECK_WEIGHTS[i] for i, ch in enumerate(vin))
    rem = total % 11
    expected = "X" if rem == 10 else str(rem)
    actual = vin[8]
    return actual == expected, actual, expected


def decode_year_candidates(char10: str, char7: str) -> list[int]:
    if char10 not in YEAR_CODES:
        return []
    idx = YEAR_CODES.index(char10)
    y1 = 1980 + idx
    y2 = y1 + 30
    # In North America, alphabetic 7th char indicates 2010–2039; numeric indicates 1980–2009.
    # For non-NA VINs this isn't guaranteed, so return both when plausible.
    candidates = [y for y in (y1, y2) if 1980 <= y <= 2039]
    if char7.isalpha() and y2 <= 2039 and y2 >= 2010:
        return [y2, y1] if y1 in candidates else [y2]
    return candidates


def query_nhtsa(vin: str, model_year: Optional[int], timeout: float) -> dict:
    base = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValuesExtended/{urllib.parse.quote(vin)}"
    params = {"format": "json"}
    if model_year:
        params["modelyear"] = str(model_year)
    url = f"{base}?{urllib.parse.urlencode(params)}"

    req = urllib.request.Request(url, headers={"User-Agent": "car-modification-plan-skill/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    results = payload.get("Results") or []
    if not results:
        return {"error": "NHTSA API 回傳空白結果"}

    row = results[0]
    extracted: dict[str, str] = {}
    for key, _ in NHTSA_FIELDS:
        val = (row.get(key) or "").strip()
        if val and val.lower() not in {"not applicable", "n/a"}:
            extracted[key] = val

    return {
        "error_code": (row.get("ErrorCode") or "").strip(),
        "error_text": (row.get("ErrorText") or "").strip(),
        "fields": extracted,
    }


def decode_vin(raw_vin: str, model_year: Optional[int], offline: bool, timeout: float) -> dict:
    cleaned = re.sub(r"[\s-]+", "", raw_vin).upper()
    out: dict = {
        "input": raw_vin,
        "normalized": cleaned,
        "length": len(cleaned),
        "is_iso_17": False,
        "offline": {},
        "nhtsa": None,
        "notes": [],
    }

    if len(cleaned) != 17:
        out["notes"].append(
            f"輸入長度為 {len(cleaned)} 碼，並非標準 17 碼 ISO VIN。"
            "（若為日本國內規格老車的短底盤號，例如 E-BE18 / E36 11 碼編號，或 BMW 後 7 碼，無法以公開 NHTSA 17 碼 VIN API 查詢，請改由原廠銘牌、車檢證或原廠選配貼紙確認。）"
        )
        return out

    if not VIN_ALLOWED_RE.match(cleaned):
        invalid_chars = sorted(set(re.findall(r"[^A-HJ-NPR-Z0-9]", cleaned)))
        out["notes"].append(
            f"包含無效字元：{', '.join(invalid_chars)}（標準 VIN 不可含 I、O、Q 或符號）"
        )
        return out

    out["is_iso_17"] = True
    wmi = cleaned[:3]
    vds = cleaned[3:9]
    vis = cleaned[9:]
    chk_ok, chk_actual, chk_expected = verify_check_digit(cleaned)
    years = decode_year_candidates(cleaned[9], cleaned[6])

    out["offline"] = {
        "wmi": wmi,
        "wmi_hint": COMMON_WMI.get(wmi, "未知（可由線上查詢補齊）"),
        "region_hint": REGION_MAP.get(cleaned[0], "未知"),
        "vds": vds,
        "vis": vis,
        "last7": cleaned[-7:],
        "serial": cleaned[-6:],
        "year_candidates": years,
        "check_digit_valid_na": chk_ok,
        "check_digit_actual": chk_actual,
        "check_digit_expected": chk_expected,
    }

    if not chk_ok:
        out["notes"].append(
            f"第 9 碼檢核碼（實際 '{chk_actual}' vs 北美公式 '{chk_expected}'）不符；"
            "若為歐規／日規車屬正常現象（非北美市場不強制第 9 碼檢核規則），若為美規車請再次核對是否抄錯。"
        )

    if not offline:
        try:
            out["nhtsa"] = query_nhtsa(cleaned, model_year, timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            out["nhtsa"] = {"error": f"線上查詢失敗：{exc}"}
            out["notes"].append("無法連線 NHTSA vPIC API，已僅顯示本地解析結果。")

    out["notes"].append(
        "公開 VIN API 僅含基礎出廠規格；若需完整原廠選配代碼（如 BMW S-code、精確車色碼與出廠日），"
        "請提供車身選配貼紙或從 mdecoder 等查詢頁貼上選配表由 Agent 整理。"
    )
    return out


def format_report(data: dict) -> str:
    lines: list[str] = [f"## VIN 解碼結果：`{data['normalized']}`"]

    if data["is_iso_17"]:
        off = data["offline"]
        lines.append("")
        lines.append("### 本地結構解析")
        lines.append(f"- WMI（前 3 碼）：`{off['wmi']}` — {off['wmi_hint']}")
        lines.append(f"- 產地區域提示：{off['region_hint']}")
        if off["year_candidates"]:
            years_s = " / ".join(str(y) for y in off["year_candidates"])
            lines.append(f"- 年份碼（第 10 碼 `{data['normalized'][9]}`）：可能為 {years_s}")
        lines.append(f"- 後 7 碼（BMW 常用查詢碼）：`{off['last7']}`")
        chk_txt = "通過" if off["check_digit_valid_na"] else f"不符（北美規則預期 `{off['check_digit_expected']}`，歐／日規可忽略）"
        lines.append(f"- 第 9 碼檢核：{chk_txt}")

    if data["nhtsa"]:
        lines.append("")
        lines.append("### NHTSA vPIC 公開資料庫查詢")
        if "error" in data["nhtsa"]:
            lines.append(f"- {data['nhtsa']['error']}")
        else:
            fields = data["nhtsa"].get("fields") or {}
            if fields:
                lines.append("")
                lines.append("| 欄位 | 查詢結果 |")
                lines.append("|------|----------|")
                for key, label in NHTSA_FIELDS:
                    if key in fields:
                        lines.append(f"| {label} | {fields[key]} |")
            else:
                lines.append("- 未查得對應車輛資料（非美規／早期車型在 NHTSA 資料庫中可能不完整）。")
            if data["nhtsa"].get("error_text"):
                lines.append(f"- API 備註：{data['nhtsa']['error_text']}")

    if data["notes"]:
        lines.append("")
        lines.append("### 備註")
        for note in data["notes"]:
            lines.append(f"- {note}")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="驗證 17 碼 VIN 並查詢 NHTSA 公開基礎車輛規格。"
    )
    parser.add_argument("vin", help="17 碼車身號碼（VIN）")
    parser.add_argument("--model-year", type=int, help="選填：指定年式以協助 NHTSA API 消歧義")
    parser.add_argument("--offline", action="store_true", help="僅做本地格式驗證與 WMI／年份解析，不連網")
    parser.add_argument("--timeout", type=float, default=10.0, help="API 連線逾時秒數（預設 10）")
    parser.add_argument("--json", action="store_true", help="輸出 JSON 格式")

    args = parser.parse_args()
    data = decode_vin(args.vin, args.model_year, args.offline, args.timeout)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))
    return 0 if data["is_iso_17"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
