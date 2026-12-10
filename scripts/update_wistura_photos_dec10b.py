"""Update foto Wistura 10 Des: foto baru + item baru, tetap hormati baris yang dihapus."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
FOLDER = Path(r"F:/Barang Ownbrand di Wistura")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_dec10b")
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

PHOTO_UPDATES = {
    "Printer": "Printer.jpeg",
    "Tenda Lipat": "Tenda Lipat.jpeg",
    "Penanak Nasi": "Penanak Nasi Listrik.jpeg",
    "Kompor Induksi Portable": "Kompor Induksi portabel.jpeg",
    "Container Box": "Container Box.jpeg",
    "Etalase": "Etalase 2.jpeg",
    "Wastafel": "Kitchen Sink 2.jpeg",
    "Panci Steamer Stainless Steel": "Panci Steamer 2.jpeg",
    "Cetakan Es": "Cetakan Es 2.jpeg",
    "Coffee Beans Non Brand": "Biji Kopi.jpeg",
    "Teh Tong Dji Jasmine": "Teh Tong Tji.jpeg",
    "Tutup Kukusan": "Klakat Kukusan.jpeg",
    "Spork": "Sendok Garpu.jpeg",
    "Baki": "Baki Kayu.jpeg",
    "Sapu Tangan Bakery": "Sapu Tangan - Keset.jpeg",
    "Sapu": "Sapu - Tong Sampah Besar - serok - Pel Lantai - Penyikat Lantai.jpeg",
    "Tong Sampah Plastik": "Sapu - Tong Sampah Besar - serok - Pel Lantai - Penyikat Lantai.jpeg",
    "Pel": "Sapu - Tong Sampah Besar - serok - Pel Lantai - Penyikat Lantai.jpeg",
    "Penyikat": "Sapu - Tong Sampah Besar - serok - Pel Lantai - Penyikat Lantai.jpeg",
    "Meja Stainless": "Meja Stainless & Centongan & Tempat Es Buah.jpeg",
    "Centongan": "Meja Stainless & Centongan & Tempat Es Buah.jpeg",
    "Tempat Es Buah": "Meja Stainless & Centongan & Tempat Es Buah.jpeg",
    "Troli": "Trolley Barang - Box Asongan.jpeg",
    "Box Asongan": "Trolley Barang - Box Asongan.jpeg",
}

NEW = [
    ("Tepung Roti Premiks", "Bahan Baku", 1, "Pack", "Tepung roti premiks untuk produksi.", "Tepung Roti Premiks.jpeg"),
    ("Botol Kecap", "Kemasan", 1, "Box", "Botol kecap untuk kemasan/saus.", "Botol Kecap.jpeg"),
    ("Keset", "Kebersihan", 1, "Pcs", "Keset untuk area outlet.", "Keset.jpeg"),
    ("Box Styrofoam", "Kemasan", 1, "Box", "Box styrofoam untuk kemasan makanan.", "Box Styrofoam.jpeg"),
    ("Cup Bucket", "Kemasan", 1, "Pack", "Cup bucket untuk kemasan makanan/minuman.", "Cup Bucket.jpeg"),
    ("Kompor Gas", "Peralatan", 1, "Unit", "Kompor gas untuk operasional dapur.", "Kompor Gas - Dispenser Teh Stainless.jpeg"),
    ("Dispenser Teh Stainless", "Peralatan", 1, "Unit", "Dispenser teh stainless untuk penyajian.", "Kompor Gas - Dispenser Teh Stainless.jpeg"),
    ("Lampu LED Anti Nyamuk", "Peralatan", 1, "Pcs", "Lampu LED anti nyamuk untuk area outlet.", "Lampu LED Anti Nyamuk.jpeg"),
    ("Kursi Stainless", "Peralatan", 1, "Pcs", "Kursi stainless untuk area pelanggan.", "Kursi Stainless.jpeg"),
    ("Nurse Cap", "Perlengkapan", 1, "Pack", "Nurse cap/hair cap untuk kru.", "Nurse Cap.jpeg"),
    ("Totebag Coklat", "Kemasan", 1, "Pack", "Totebag coklat untuk pelanggan.", "Totebag Coklat.jpeg"),
    ("Totebag Merah", "Kemasan", 1, "Pack", "Totebag merah untuk pelanggan.", "Totebag Merah & Aluminium Foil.jpeg"),
    ("Aluminium Foil", "Kemasan", 1, "Roll", "Aluminium foil untuk pengemasan.", "Totebag Merah & Aluminium Foil.jpeg"),
    ("Serok", "Kebersihan", 1, "Pcs", "Serok sampah untuk kebersihan.", "Sapu - Tong Sampah Besar - serok - Pel Lantai - Penyikat Lantai.jpeg"),
    ("Arora Cendol", "Bahan Baku", 1, "Box", "Cendol Arora untuk minuman/dessert.", "Arora Cendol.jpeg"),
    ("Apron Bright", "Perlengkapan", 1, "Paket", "Apron Bright untuk kru outlet.", "dc43fa7e-a9d8-4362-9901-f9a475d2e8bf.jpeg"),
]

THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
TEXT_ALIGN = Alignment(horizontal="left", vertical="center", wrap_text=True)
CENTER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)


def image_bytes(img) -> bytes | None:
    ref = getattr(img, "ref", None)
    if ref is None or not hasattr(ref, "getvalue"):
        return None
    return ref.getvalue()


def thumb(path: Path, tag: str) -> Path:
    out = TEMP / f"{tag}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def main() -> None:
    src = load_workbook(PATH)
    old = src["List Barang"]

    current_images = {}
    for img in old._images:
        row = img.anchor._from.row + 1
        data = image_bytes(img)
        if data:
            fmt = (getattr(img, "format", "png") or "png").lower()
            ext = "jpg" if fmt in ("jpeg", "jpg") else fmt
            p = TEMP / f"old_{row:03d}.{ext}"
            p.write_bytes(data)
            current_images[row] = (p, img.width, img.height)

    rows = []
    existing_names = set()
    for r in range(2, old.max_row + 1):
        values = [old.cell(row=r, column=c).value for c in range(1, 9)]
        name = values[2]
        existing_names.add(name)
        image = current_images.get(r)
        if name in PHOTO_UPDATES:
            photo = FOLDER / PHOTO_UPDATES[name]
            if photo.exists():
                image = (thumb(photo, f"upd_{name.replace(' ', '_')}"), None, None)
        rows.append({"values": values, "image": image})

    for nama, kategori, qty, unit, ket, file in NEW:
        if nama in existing_names:
            continue
        photo = FOLDER / file
        image = (thumb(photo, f"new_{nama.replace(' ', '_')}"), None, None) if photo.exists() else None
        rows.append({
            "values": [None, kategori, nama, qty, unit, None, None, ket],
            "image": image,
        })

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
    for col, width in {"A": 5, "B": 18, "C": 32, "D": 8, "E": 11, "F": 13, "G": 20, "H": 48}.items():
        ws.column_dimensions[col].width = width

    for i, item in enumerate(rows, start=1):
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

    last = len(rows) + 1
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
