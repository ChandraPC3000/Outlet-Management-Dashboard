"""Gabungkan item Wistura yang berakhiran angka 2/3/4 (foto duplikat).

- Qty digabung.
- Foto terbaik dipakai.
- Baris duplikat dihapus.
- Air Fryer 2 dipisah menjadi AC Portable karena fotonya AC, bukan air fryer.
"""

from __future__ import annotations

from copy import copy
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
FOLDER = Path(r"F:/Barang Ownbrand di Wistura")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_merge")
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

GROUPS = {
    "Chiller": ["Chiller", "Chiller 2"],
    "Freezer": ["Freezer", "Freezer 2", "Freezer 3", "Freezer 4"],
    "Kabel Roll": ["Kabel Roll", "Kabel Roll 2"],
    "Gelas Plastik": ["Gelas Plastik", "Gelas Plastik 2"],
    "Kotak Makanan Bright": [
        "Kotak Makanan Bright",
        "Kotak Makanan Bright 2",
        "Kotak Makanan Bright 3",
    ],
    "Thinwall Flat Cup": ["Thinwall Flat Cup", "Thinwall Flat Cup 2"],
}
BEST_PHOTO = {
    "Chiller": "Chiller.jpeg",
    "Freezer": "Freezer 3.jpeg",
    "Kabel Roll": "Kabel Roll.jpeg",
    "Gelas Plastik": "Gelas Plastik 2.jpeg",
    "Kotak Makanan Bright": "Kotak Makanan Bright 2.jpeg",
    "Thinwall Flat Cup": "Thinwall Flat Cup.JPEG",
}


def _image_bytes(img) -> bytes | None:
    ref = getattr(img, "ref", None)
    if ref is None:
        return None
    if hasattr(ref, "getvalue"):
        return ref.getvalue()
    if hasattr(ref, "read"):
        return ref.read()
    return None


def _thumb(path: Path, tag: str) -> Path:
    out = TEMP / f"{tag}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def main() -> None:
    wb = load_workbook(PATH)
    ws = wb["List Barang"]

    # Simpan data + gambar per baris.
    rows = []
    for r in range(2, ws.max_row + 1):
        values = [ws.cell(row=r, column=c).value for c in range(1, 9)]
        styles = [copy(ws.cell(row=r, column=c)._style) for c in range(1, 9)]
        image = None
        for img in ws._images:
            if img.anchor._from.row + 1 == r:
                data = _image_bytes(img)
                if data:
                    p = TEMP / f"row_{r:03d}.png"
                    p.write_bytes(data)
                    image = (p, img.width, img.height)
                break
        rows.append({"row": r, "values": values, "styles": styles, "image": image})

    by_name = {row["values"][2]: row for row in rows}
    remove_rows = set()
    for target_name, names in GROUPS.items():
        target = by_name.get(target_name)
        if not target:
            continue
        total = 0
        unit = target["values"][4]
        for name in names:
            item = by_name.get(name)
            if not item:
                continue
            try:
                total += float(item["values"][3] or 0)
            except (TypeError, ValueError):
                pass
            if item["row"] != target["row"]:
                remove_rows.add(item["row"])
        target["values"][3] = int(total) if float(total).is_integer() else total
        target["values"][4] = unit
        # Ganti foto target dengan foto terbaik.
        photo = FOLDER / BEST_PHOTO[target_name]
        if photo.exists():
            target["image"] = (_thumb(photo, f"best_{target_name.replace(' ', '_')}"), None, None)

    # Koreksi nama Air Fryer 2 (fotonya AC portable).
    for row in rows:
        if row["values"][2] == "Air Fryer 2":
            row["values"][2] = "AC Portable Midea"
            row["values"][7] = "AC portable Midea untuk ruangan outlet."

    wb_new = Workbook()
    ws_new = wb_new.active
    ws_new.title = "List Barang"

    # Header + lebar kolom.
    for c in range(1, 9):
        src = ws.cell(row=1, column=c)
        dst = ws_new.cell(row=1, column=c, value=src.value)
        dst._style = copy(src._style)
    for col in "ABCDEFGH":
        ws_new.column_dimensions[col].width = ws.column_dimensions[col].width
    ws_new.row_dimensions[1].height = ws.row_dimensions[1].height or 30

    out_row = 2
    no = 1
    for row in rows:
        if row["row"] in remove_rows:
            continue
        for c in range(1, 9):
            dst = ws_new.cell(row=out_row, column=c, value=row["values"][c - 1])
            dst._style = row["styles"][c - 1]
            dst.alignment = Alignment(
                horizontal="center" if c in (1, 4, 5, 6, 7) else "left",
                vertical="center",
                wrap_text=True,
            )
        ws_new.cell(row=out_row, column=1, value=no)
        ws_new.row_dimensions[out_row].height = 66 if row["image"] else 60
        if row["image"]:
            path, width, height = row["image"]
            img = XLImage(str(path))
            if width and height:
                img.width = width
                img.height = height
            else:
                ratio = min(105 / img.width, 76 / img.height)
                img.width = int(img.width * ratio)
                img.height = int(img.height * ratio)
            ws_new.add_image(img, f"G{out_row}")
            ws_new.cell(row=out_row, column=7).value = None
        out_row += 1
        no += 1

    last = out_row - 1
    ws_new.freeze_panes = "A2"
    ws_new.auto_filter.ref = f"A1:H{last}"

    dv_kat = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dv_unit = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dv_qty = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    ws_new.add_data_validation(dv_kat)
    ws_new.add_data_validation(dv_unit)
    ws_new.add_data_validation(dv_qty)
    dv_kat.add(f"B2:B{last}")
    dv_unit.add(f"E2:E{last}")
    dv_qty.add(f"D2:D{last}")

    ref = wb_new.create_sheet("Referensi")
    ref["A1"] = "Kategori Barang"
    ref["B1"] = "Unit"
    for i, value in enumerate(KATEGORI, start=2):
        ref.cell(row=i, column=1, value=value)
    for i, value in enumerate(UNIT, start=2):
        ref.cell(row=i, column=2, value=value)
    ref.sheet_state = "hidden"

    try:
        wb_new.save(PATH)
        print(f"Output: {PATH}")
    except PermissionError:
        alt = PATH.with_name(PATH.stem + "_updated.xlsx")
        wb_new.save(alt)
        print(f"File terkunci. Output: {alt}")
    print(f"Total baris: {last}; dihapus: {len(remove_rows)}")


if __name__ == "__main__":
    main()
