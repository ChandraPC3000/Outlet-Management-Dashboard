"""Pisahkan item Wistura yang namanya mengandung '&' menjadi 2 item."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_split")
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

# nama lama -> daftar (nama baru, kategori, qty, unit, keterangan)
SPLIT = {
    "Gerobak & Wadah Penyimpanan": [
        ("Gerobak", "Peralatan", 1, "Unit", "Gerobak untuk handling barang."),
        ("Wadah Penyimpanan", "Peralatan", 1, "Unit", "Wadah/box penyimpanan barang."),
    ],
    "Seragam & APD": [
        ("Seragam", "Perlengkapan", 1, "Set", "Seragam kru food service."),
        ("APD", "Perlengkapan", 1, "Set", "Alat pelindung diri kru."),
    ],
    "Centongan & Tempat Es Buah": [
        ("Centongan", "Peralatan", 2, "Pcs", "Centongan untuk sajian es buah."),
    ],
    "Cup Bright 2 & Plastik Merah": [
        ("Cup Bright 2", "Kemasan", 20, "Pack", "Cup Bright varian 2."),
        ("Plastik Merah", "Kemasan", 20, "Pack", "Plastik kemasan warna merah."),
    ],
    "Totebag Putih & Tusuk Sate": [
        ("Totebag Putih", "Kemasan", 10, "Pack", "Totebag putih untuk pelanggan."),
    ],
}
# Qty tambahan untuk item existing hasil pemisahan.
ADD_QTY = {
    "Tempat Es Buah": 2,
    "Tusuk Sate": 10,
}

THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
TEXT_ALIGN = Alignment(horizontal="left", vertical="center", wrap_text=True)
CENTER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _image_bytes(img) -> bytes | None:
    ref = getattr(img, "ref", None)
    if ref is None:
        return None
    if hasattr(ref, "getvalue"):
        return ref.getvalue()
    return None


def main() -> None:
    src = load_workbook(PATH)
    old = src["List Barang"]

    images = {}
    for img in old._images:
        row = img.anchor._from.row + 1
        data = _image_bytes(img)
        if data:
            p = TEMP / f"row_{row:03d}.png"
            p.write_bytes(data)
            images[row] = (p, img.width, img.height)

    output = []
    for src_row in range(2, old.max_row + 1):
        values = [old.cell(row=src_row, column=c).value for c in range(1, 9)]
        name = values[2]
        if name in SPLIT:
            for new_name, kategori, qty, unit, ket in SPLIT[name]:
                output.append({
                    "values": [None, kategori, new_name, qty, unit, None, None, ket],
                    "image": images.get(src_row),
                })
            continue
        if name in ADD_QTY:
            try:
                values[3] = float(values[3] or 0) + ADD_QTY[name]
                if float(values[3]).is_integer():
                    values[3] = int(values[3])
            except (TypeError, ValueError):
                pass
        output.append({"values": values, "image": images.get(src_row)})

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

    widths = {"A": 5, "B": 18, "C": 32, "D": 8, "E": 11, "F": 13, "G": 20, "H": 48}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    for i, item in enumerate(output, start=1):
        r = i + 1
        values = item["values"]
        values[0] = i
        for c in range(1, 9):
            value = values[c - 1]
            cell = ws.cell(row=r, column=c, value=value)
            cell.border = BORDER
            cell.alignment = CENTER_ALIGN if c in (1, 4, 5, 6, 7) else TEXT_ALIGN
            if isinstance(value, (datetime, date)):
                cell.number_format = "dd-mmm-yyyy"
            elif isinstance(value, (int, float)):
                cell.number_format = "#,##0.0" if isinstance(value, float) and not float(value).is_integer() else "#,##0"
        ws.row_dimensions[r].height = 66 if item["image"] else 60

        if item["image"]:
            path, width, height = item["image"]
            img = XLImage(str(path))
            if width and height:
                img.width = width
                img.height = height
            else:
                ratio = min(105 / img.width, 76 / img.height)
                img.width = int(img.width * ratio)
                img.height = int(img.height * ratio)
            ws.add_image(img, f"G{r}")
            ws.cell(row=r, column=7).value = None

    last = len(output) + 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:H{last}"

    dvk = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dvu = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dvq = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    for dv in (dvk, dvu, dvq):
        ws.add_data_validation(dv)
    dvk.add(f"B2:B{last}")
    dvu.add(f"E2:E{last}")
    dvq.add(f"D2:D{last}")

    ref = wb.create_sheet("Referensi")
    ref["A1"] = "Kategori Barang"
    ref["B1"] = "Unit"
    for i, value in enumerate(KATEGORI, start=2):
        ref.cell(row=i, column=1, value=value)
    for i, value in enumerate(UNIT, start=2):
        ref.cell(row=i, column=2, value=value)
    ref.sheet_state = "hidden"

    try:
        wb.save(PATH)
        print(f"Output: {PATH}")
    except PermissionError:
        alt = PATH.with_name(PATH.stem + "_updated.xlsx")
        wb.save(alt)
        print(f"File terkunci. Output: {alt}")
    print(f"Total baris: {last}; images: {len(ws._images)}")


if __name__ == "__main__":
    main()
