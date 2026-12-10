"""Foto susulan 10 Des: Cup Bright Kecil, Sumpit, Thermal Pack, Sticker Bright."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
FOLDER = Path(r"F:/Barang Ownbrand di Wistura")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_dec10")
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

PHOTOS = {
    "Cup Kecil": "Cup Bright Kecil.jpeg",
    "Sumpit": "Sumpit.jpeg",
    "Thermal Pack": "Thermal Pack.jpeg",
}

NEW = ("Sticker Bright", "Kemasan", 1, "Pack", "Sticker branding Bright untuk kemasan/outlet.", "Sticker Bright.jpeg")


def thumb(path: Path, tag: str) -> Path:
    out = TEMP / f"{tag}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def add_image(ws, row: int, filename: str) -> bool:
    path = FOLDER / filename
    if not path.exists():
        return False
    img = XLImage(str(thumb(path, f"row_{row}")))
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

    for row in range(2, ws.max_row + 1):
        name = ws.cell(row=row, column=3).value
        if name in PHOTOS:
            if name == "Cup Kecil":
                ws.cell(row=row, column=3, value="Cup Bright Kecil")
            add_image(ws, row, PHOTOS[name])

    last = ws.max_row
    existing_nos = [int(c.value) for c in ws["A"] if isinstance(c.value, (int, float))]
    next_no = max(existing_nos) + 1 if existing_nos else 1
    r = last + 1
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    vals = {
        1: next_no,
        2: NEW[1],
        3: NEW[0],
        4: NEW[2],
        5: NEW[3],
        7: "Foto menyusul",
        8: NEW[4],
    }
    for c in range(1, 9):
        cell = ws.cell(row=r, column=c, value=vals.get(c))
        cell.border = border
        cell.font = Font(size=11)
        cell.alignment = Alignment(
            horizontal="center" if c in (1, 4, 5, 6, 7) else "left",
            vertical="center",
            wrap_text=True,
        )
    ws.row_dimensions[r].height = 66
    add_image(ws, r, NEW[5])

    new_last = ws.max_row
    ws.data_validations.dataValidation = []
    dvk = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dvu = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dvq = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    for dv in (dvk, dvu, dvq):
        ws.add_data_validation(dv)
    dvk.add(f"B2:B{new_last}")
    dvu.add(f"E2:E{new_last}")
    dvq.add(f"D2:D{new_last}")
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
