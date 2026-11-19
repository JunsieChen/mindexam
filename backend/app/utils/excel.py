import csv
import io

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


def read_table(file_name: str, content: bytes) -> list[list[str]]:
    """读取 xlsx / csv 为二维字符串数组（含表头行）"""
    lower = (file_name or "").lower()
    if lower.endswith(".csv"):
        text = content.decode("utf-8-sig", errors="ignore")
        rows = list(csv.reader(io.StringIO(text)))
        return [[(c or "").strip() for c in row] for row in rows if any((c or "").strip() for c in row)]
    if lower.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(content), data_only=True)
        ws = wb.active
        rows = []
        for row in ws.iter_rows(values_only=True):
            values = [("" if v is None else str(v)).strip() for v in row]
            if any(values):
                rows.append(values)
        return rows
    raise ValueError("仅支持 .xlsx / .xlsm / .csv 格式")


def build_workbook(title: str, headers: list[str], example: list[list[str]], note: str = "") -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    header_fill = PatternFill("solid", fgColor="EDE7FF")
    for idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=idx, value=header)
        cell.font = Font(bold=True, color="4B32C3")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[cell.column_letter].width = 18
    start = 2
    if note:
        ws.cell(row=2, column=1, value=note).font = Font(color="999999", italic=True)
        start = 3
    for r, row in enumerate(example, start=start):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=value)
    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()
