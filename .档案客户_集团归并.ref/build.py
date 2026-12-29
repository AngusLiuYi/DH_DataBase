# -*- coding: utf-8 -*-
"""生成「档案客户_集团归并.xlsx」：Sheet1 合并后公司名称清单；Sheet2 集团归属逐行说明。"""
import json
import os
import sys
from collections import Counter

try:
    import openpyxl
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "openpyxl>=3.1.0"])
    import openpyxl

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

WORK_DIR = r"D:/AI/DH_DataBase/.档案客户_集团归并.ref"
DATA_FILE = os.path.join(WORK_DIR, "merge_data.json")
OUTPUT = r"D:/AI/DH_DataBase/档案客户_集团归并.xlsx"
TITLE = "档案客户 集团归并清单"


def xl_color(css_hex: str) -> str:
    value = css_hex.removeprefix("#").upper()
    if len(value) != 6:
        raise ValueError(f"Expected #RRGGBB, got: {css_hex}")
    return "FF" + value


XL_PRIMARY = xl_color("#4472C4")
XL_WHITE = xl_color("#FFFFFF")
XL_LIGHT = xl_color("#D9E2F3")
XL_BORDER = xl_color("#BFBFBF")
XL_TEXT = xl_color("#1A1A1A")
XL_MUTED = xl_color("#5A5A5A")

THIN = Side(style="thin", color=XL_BORDER)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

HEADER_FILL = PatternFill("solid", fgColor=XL_PRIMARY)
HEADER_FONT = Font(name="微软雅黑", size=11, bold=True, color=XL_WHITE)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center")

BODY_FONT = Font(name="微软雅黑", size=10, color=XL_TEXT)
BODY_ALIGN = Alignment(horizontal="left", vertical="center")
WRAP_ALIGN = Alignment(horizontal="left", vertical="center", wrap_text=True)
MUTED_FONT = Font(name="微软雅黑", size=10, color=XL_MUTED)

with open(DATA_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

rows = data["rows"]
merged = set(data["merged_names"])
independent_label = data["independent_label"]

# ---- 数据校验：口径闭环 归入集团 + 独立 = 79 ----
assert len(rows) == 79, f"原始行数应为 79，实际 {len(rows)}"
assert len({r["name"] for r in rows}) == 79, "原始名称存在重复"
counts = Counter(r["group"] for r in rows)
merged_total = sum(v for k, v in counts.items() if k in merged)
ind_total = counts.get(independent_label, 0)
assert merged_total + ind_total == len(rows), "归入集团 + 独立 未闭环到 79"
assert set(counts) - merged == {independent_label}, "出现未登记的归属标签"

# ---- Sheet1 内容：按源表首现顺序，集团只出现一次，独立公司保留原全称 ----
sheet1_names = []
seen_groups = set()
for r in rows:
    g = r["group"]
    if g in merged:
        if g not in seen_groups:
            seen_groups.add(g)
            sheet1_names.append(g)
    else:
        sheet1_names.append(r["name"])
assert len(sheet1_names) == len(merged) + ind_total, f"Sheet1 名称数应为 {len(merged) + ind_total}，实际 {len(sheet1_names)}"

wb = Workbook()
wb.properties.title = TITLE

# ================= Sheet1：公司名称（严格单列） =================
ws1 = wb.active
ws1.title = "公司名称"
ws1.sheet_properties.tabColor = XL_PRIMARY

ws1["A1"] = "公司名称"
ws1["A1"].fill = HEADER_FILL
ws1["A1"].font = HEADER_FONT
ws1["A1"].alignment = HEADER_ALIGN
ws1["A1"].border = BOX
ws1.row_dimensions[1].height = 26

for i, name in enumerate(sheet1_names, start=2):
    c = ws1.cell(row=i, column=1, value=name)
    c.font = BODY_FONT
    c.alignment = BODY_ALIGN
    c.border = BOX

ws1.column_dimensions["A"].width = 46
ws1.freeze_panes = "A2"
ws1.auto_filter.ref = f"A1:A{1 + len(sheet1_names)}"

# ================= Sheet2：集团归属说明（逐行可筛选） =================
ws2 = wb.create_sheet("集团归属说明")
ws2.sheet_properties.tabColor = XL_LIGHT

headers = ["归属主体（对应 Sheet1）", "原始公司名称（源表 D 列）", "归并依据 / 说明"]
for col, text in enumerate(headers, start=1):
    c = ws2.cell(row=1, column=col, value=text)
    c.fill = HEADER_FILL
    c.font = HEADER_FONT
    c.alignment = HEADER_ALIGN
    c.border = BOX
ws2.row_dimensions[1].height = 26

for i, r in enumerate(rows, start=2):
    a = ws2.cell(row=i, column=1, value=r["group"])
    a.font = MUTED_FONT if r["group"] == independent_label else BODY_FONT
    a.alignment = WRAP_ALIGN
    a.border = BOX

    b = ws2.cell(row=i, column=2, value=r["name"])
    b.font = BODY_FONT
    b.alignment = WRAP_ALIGN
    b.border = BOX

    c = ws2.cell(row=i, column=3, value=r["basis"])
    c.font = MUTED_FONT
    c.alignment = WRAP_ALIGN
    c.border = BOX

ws2.column_dimensions["A"].width = 26
ws2.column_dimensions["B"].width = 44
ws2.column_dimensions["C"].width = 54
ws2.freeze_panes = "A2"
ws2.auto_filter.ref = f"A1:C{1 + len(rows)}"

wb.save(OUTPUT)

print(f"OK -> {OUTPUT}")
print(f"Sheet1 公司名称：{len(sheet1_names)} 个（{len(merged)} 个合并主体 + {ind_total} 家独立）")
print(f"Sheet2 归属明细：{len(rows)} 行")
for k in data["merged_names"]:
    print(f"  {k}: {counts[k]} 家")
print(f"  {independent_label}: {ind_total} 家")
