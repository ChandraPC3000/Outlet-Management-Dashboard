"""Tambahan foto susulan: Spork + 3 item baru dari folder Wistura."""

from __future__ import annotations

from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
FOLDER = Path(r"F:/Barang Ownbrand di Wistura")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_photos2")
TEMP.mkdir(parents=True, exist_ok=True)

KATEGORI = [
    "Makanan", "Minuman", "Bahan Baku", "Peralatan", "Kemasan",
    "Kebersihan", "Gas", "Perlengkapan",
]
UNIT = [
    "Pcs", "Pack", "Dus", "Box", "Kg", "Liter", "Botol", "Kaleng",
    "Roll", "Unit", "Set", "Tabung", "Paket", "Karung", "Kardus",
    "Plastik", "Dirigen", "Pak",
]

EXTRA = [
    ("Jays Spice Herbs Seasonings", "Bahan Baku", 1, "Box", "Aneka bumbu dan rempah Jays untuk seasoning.", "Spice Herbs Seasonings.jpeg"),
    ("Botol Kecil Bright", "Kemasan", 1, "Box", "Botol kecil Bright untuk kemasan produk.", "Botol Kecil Bright.jpeg"),
    ("Thinwall Flat Cup 2", "Kemasan", 10, "Pack", "Cup thinwall flat varian tambahan untuk kemasan.", "Thinwall Flat Cup 2.jpeg"),
]


def thumb(path: Path, row: int) -> Path:
    out = TEMP / f"thumb_{row:03d}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def add_image(ws, row: int, filename: str) -> bool:
    path = FOLDER / filename
    if not path.exists():
        return False
    img = XLImage(str(thumb(path, row)))
    ratio = min(105 / img.width, 76 / img.height)
    img.width = int(img.width * ratio)
    img.height = int(img.height * ratio)
    ws.add_image(img, f"G{row}")
    ws.cell(row=row, column=7).value = None
    ws.row_dimensions[row].height = 66
    return True


def main() -> None:
    wb = load_workbook(PATH)
    ws = wb["List Barang"]

    # Foto Spork yang sebelumnya menyusul.
    for row in range(2, ws.max_row + 1):
        if ws.cell(row=row, column=3).value == "Spork":
            add_image(ws, row, "Spork.jpeg")
            break

    last = ws.max_row
    style_row = last
    existing_nos = [int(c.value) for c in ws["A"] if isinstance(c.value, (int, float))]
    next_no = max(existing_nos) + 1 if existing_nos else 1

    for i, (nama, kategori, qty, unit, ket, file) in enumerate(EXTRA, start=1):
        r = last + i
        for c in range(1, 9):
            ws.cell(row=r, column=c)._style = copy(ws.cell(row=style_row, column=c)._style)
        ws.cell(row=r, column=1, value=next_no + i - 1)
        ws.cell(row=r, column=2, value=kategori)
        ws.cell(row=r, column=3, value=nama)
        ws.cell(row=r, column=4, value=qty)
        ws.cell(row=r, column=5, value=unit)
        ws.cell(row=r, column=8, value=ket)
        ws.row_dimensions[r].height = 66
        for c in range(1, 9):
            ws.cell(row=r, column=c).alignment = Alignment(
                horizontal="center" if c in (1, 4, 5, 6, 7) else "left",
                vertical="center",
                wrap_text=True,
            )
        add_image(ws, r, file)

    new_last = ws.max_row
    ws.data_validations.dataValidation = []
    dv_kat = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dv_unit = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dv_qty = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    ws.add_data_validation(dv_kat)
    ws.add_data_validation(dv_unit)
    ws.add_data_validation(dv_qty)
    dv_kat.add(f"B2:B{new_last}")
    dv_unit.add(f"E2:E{new_last}")
    dv_qty.add(f"D2:D{new_last}")
    ws.auto_filter.ref = f"A1:H{new_last}"

    try:
        wb.save(PATH)
        print(f"Output: {PATH}")
    except PermissionError:
        alt = PATH.with_name(PATH.stem + "_updated.xlsx")
        wb.save(alt)
        print(f"File terkunci. Output: {alt}")
    print(f"Total baris: {new_last}; foto: {len(ws._images)}")


if __name__ == "__main__":
    main()
