"""Rebuild bersih file Wistura agar tidak kena 'repair' Excel.

Membaca data + gambar dari file lama, lalu menulis ulang workbook baru
dengan style/format baru (bukan menyalin style index dari workbook lama).
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

SRC = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
OUT = Path(r"F:/2026_12 List Barang di Wistura (1)_clean.xlsx")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_clean")
TEMP.mkdir(parents=True, exist_ok=True)

KATEGORI = [
    "Makanan", "Minuman", "Bahan Baku", "Peralatan", "Kemasan",
    "Kebersihan", "Gas", "Perlengkapan",
]
UNIT = [
    "Pcs", "Pack", "Dus", "Box", "Kg", "Liter", "Botol", "Kaleng",
    "Roll", "Unit", "Set", "Tabung", "Paket", "Karung", "Kardus",
    "Plastik", "Dirigen", "Pak", "Krat",
]

THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
TEXT_ALIGN = Alignment(horizontal="left", vertical="center", wrap_text=True)
CENTER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def main() -> None:
    src = load_workbook(SRC)
    old = src["List Barang"]

    # Ambil gambar per baris.
    images = {}
    for img in old._images:
        row = img.anchor._from.row + 1
        ref = getattr(img, "ref", None)
        if ref is None or not hasattr(ref, "getvalue"):
            continue
        fmt = (getattr(img, "format", "png") or "png").lower()
        ext = "jpg" if fmt in ("jpeg", "jpg") else fmt
        path = TEMP / f"row_{row:03d}.{ext}"
        path.write_bytes(ref.getvalue())
        images[row] = (path, img.width, img.height)

    wb = Workbook()
    ws = wb.active
    ws.title = "List Barang"

    headers = [old.cell(row=1, column=c).value for c in range(1, 9)]
    for c, name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=c, value=name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        cell.border = BORDER
    ws.row_dimensions[1].height = 30

    widths = {"A": 5, "B": 18, "C": 34, "D": 8, "E": 11, "F": 13, "G": 20, "H": 50}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    for out_row, src_row in enumerate(range(2, old.max_row + 1), start=2):
        for c in range(1, 9):
            value = old.cell(row=src_row, column=c).value
            cell = ws.cell(row=out_row, column=c, value=value)
            cell.border = BORDER
            cell.alignment = CENTER_ALIGN if c in (1, 4, 5, 6, 7) else TEXT_ALIGN
            if isinstance(value, (datetime, date)):
                cell.number_format = "dd-mmm-yyyy"
            elif isinstance(value, (int, float)):
                cell.number_format = "#,##0.0" if isinstance(value, float) and not float(value).is_integer() else "#,##0"
        ws.row_dimensions[out_row].height = 66 if src_row in images else 60

        if src_row in images:
            path, width, height = images[src_row]
            img = XLImage(str(path))
            if width and height:
                img.width = width
                img.height = height
            else:
                ratio = min(105 / img.width, 76 / img.height)
                img.width = int(img.width * ratio)
                img.height = int(img.height * ratio)
            ws.add_image(img, f"G{out_row}")
            ws.cell(row=out_row, column=7).value = None

    last = old.max_row
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:H{last}"

    dv_kat = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dv_unit = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dv_qty = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    ws.add_data_validation(dv_kat)
    ws.add_data_validation(dv_unit)
    ws.add_data_validation(dv_qty)
    dv_kat.add(f"B2:B{last}")
    dv_unit.add(f"E2:E{last}")
    dv_qty.add(f"D2:D{last}")

    ref = wb.create_sheet("Referensi")
    ref["A1"] = "Kategori Barang"
    ref["B1"] = "Unit"
    for i, value in enumerate(KATEGORI, start=2):
        ref.cell(row=i, column=1, value=value)
    for i, value in enumerate(UNIT, start=2):
        ref.cell(row=i, column=2, value=value)
    ref.sheet_state = "hidden"

    wb.save(OUT)
    print(f"Clean output: {OUT} ({OUT.stat().st_size/1e6:.2f} MB)")
    print(f"Rows: {last}; images: {len(ws._images)}")


if __name__ == "__main__":
    main()
