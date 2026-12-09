"""Tambahkan foto ke item baru Wistura + item tambahan dari folder foto."""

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
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_photos")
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

# Nama barang di sheet -> file foto.
FOTO = {
    "Cheese Sauce": "Saus Keju Gourmet.jpeg",
    "Nestle Carnation": "Susu Kaleng.jpeg",
    "Tepung Bumbu Ayam Sachet": "Bumbu Racik Ayam Goreng.JPEG",
    "Tepung Ayam Goreng Krispi": "Bumbu Racik Ayam Goreng.JPEG",
    "Paket Tepung Ayam": "Bumbu Racik Ayam Goreng.JPEG",
    "Teh Pak Kecil": "Teh Gopek.jpeg",
    "Teh Tong Dji Jasmine": "Tongtji.jpeg",
    "Kosena Jelly Cendol": "Crystal Jelly.JPEG",
    "Brown Sugar Jelly": "Crystal Jelly.JPEG",
    "Brams Basil": "Daun Basil.jpeg",
    "Thyme": "Dried Thyme.JPEG",
    "Ginger Powder": "Ginger Powder.JPEG",
    "Garlic Powder": "Garlic Powder & Thyme Leaves.JPEG",
    "Paprika Powder": "Bumbu & Rempah.JPEG",
    "Oregano Non Brand": "Bumbu & Rempah.JPEG",
    "Garlic Oil": "Garlic Oil.JPEG",
    "Jays Garlic": "Garlic Powder & Thyme Leaves.JPEG",
    "Jays Thyme": "Dried Thyme.JPEG",
    "Jackfruit Jelly": "Jelly Jackfruit.JPEG",
    "Palmfita Deep Frying Fat": "Palmvita Deep Frying Fat.JPEG",
    "Frieste Hazelnut Syrup": "Sirup Frieste.JPEG",
    "Frieste French Mocca Syrup": "Sirup Frieste.JPEG",
    "Mysterious Substance (Aren Syrup?)": "Aren Sirup.JPEG",
    "Euro Gourmet Saus Sambal Extra Pedas": "euro gourmet saus sambal extra pedas.JPEG",
    "Celery Powder Granology": "Bumbu & Rempah.JPEG",
    "Food Republic Onion Powder": "Bumbu & Rempah.JPEG",
    "Paprika Non Brand New": "Bumbu & Rempah.JPEG",
    "Onion Powder Granology": "Bumbu & Rempah.JPEG",
    "Maxcreamer": "MaxCreamer.JPEG",
    "Gula Pasir Sachet": "Gula Kristal Putih.JPEG",
    "Ladaku 250 gr": "Ladaku.JPEG",
    "Jays Mustard Ground": "Saus Katsu Perisa Vanila Mustard Ground.JPEG",
    "Jays Fennel Ground": "Bumbu & Rempah.JPEG",
    "Golden Brown Vanilla": "Saus Katsu Perisa Vanila Mustard Ground.JPEG",
    "Kikkoman Katsu Sauce": "Saus Katsu Perisa Vanila Mustard Ground.JPEG",
    "Tisu Jolly Dapur": "Tisu Restoran Jolly.JPEG",
    "Gas Pink": "Bright Gas.jpeg",
}

# Item baru dari foto yang belum ada di list.
EXTRA = [
    ("Map Dokumen", "Perlengkapan", 1, "Pcs", "Map dokumen untuk administrasi outlet.", "Map Dokumen.JPEG"),
    ("Kasur Lipat", "Perlengkapan", 1, "Unit", "Kasur lipat untuk kru/istirahat.", "Kasur Lipat.JPEG"),
    ("Air Fryer", "Peralatan", 1, "Unit", "Air fryer untuk produksi menu.", "Air Fryer.JPEG"),
    ("Air Fryer 2", "Peralatan", 1, "Unit", "Air fryer tambahan untuk produksi menu.", "Air Fryer 2.JPEG"),
    ("Kulkas", "Peralatan", 1, "Unit", "Kulkas penyimpanan bahan/minuman.", "Kulkas.JPEG"),
    ("Toa", "Perlengkapan", 1, "Unit", "Toa/megafon untuk pengumuman operasional.", "Toa.JPEG"),
    ("Digital Kitchen Scale", "Peralatan", 1, "Unit", "Timbangan digital untuk takaran bahan.", "Digital Kitchen Scale.JPEG"),
    ("Rak UMKM", "Peralatan", 1, "Unit", "Rak display produk UMKM.", "Rak UMKM.JPEG"),
    ("Plastik Bening", "Kemasan", 10, "Pack", "Plastik bening untuk pengemasan.", "Plastik Bening.JPEG"),
    ("Tong Sampah Plastik", "Kebersihan", 2, "Pcs", "Tong sampah plastik area outlet.", "Tong Sampah Plastik.JPEG"),
    ("Panci Stainless Steel Besar", "Peralatan", 1, "Unit", "Panci stainless besar untuk produksi.", "Panci Stainless Steel Besar.JPEG"),
    ("Kipas Angin Cosmos", "Peralatan", 1, "Unit", "Kipas angin untuk sirkulasi udara area produksi.", "Kipas Angin Cosmos.JPEG"),
    ("Ice Gel", "Peralatan", 4, "Pcs", "Ice gel untuk menjaga suhu dingin.", "Ice Gel.JPEG"),
    ("Lid Paper Bowl Nesto", "Kemasan", 10, "Pack", "Tutup paper bowl untuk kemasan makanan.", "Lid Paper Bowl Nesto.JPEG"),
    ("Food Tray", "Peralatan", 2, "Pcs", "Tray untuk penyajian/membawa makanan.", "Food Tray.JPEG"),
    ("Freezer 4", "Peralatan", 1, "Unit", "Freezer tambahan untuk frozen food.", "Freezer 4.JPEG"),
    ("Tempat Es Buah", "Peralatan", 2, "Pcs", "Tempat saji es buah.", "Tempat Es Buah.JPEG"),
    ("Cetakan Es", "Peralatan", 2, "Pcs", "Cetakan es untuk produksi minuman.", "Cetakan Es.JPEG"),
    ("Macchiato Cream Cheese", "Bahan Baku", 2, "Botol", "Sirup/krimer macchiato cream cheese untuk minuman.", "Macchiato Cream Cheese.JPEG"),
    ("Thinwall Flat Cup", "Kemasan", 10, "Pack", "Cup thinwall flat untuk kemasan makanan/minuman.", "Thinwall Flat Cup.JPEG"),
]


def _thumb(path: Path, row: int) -> Path:
    out = TEMP / f"thumb_{row:03d}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def _add_image(ws, row: int, filename: str) -> bool:
    path = FOLDER / filename
    if not path.exists():
        return False
    thumb = _thumb(path, row)
    img = XLImage(str(thumb))
    ratio = min(105 / img.width, 76 / img.height)
    img.width = int(img.width * ratio)
    img.height = int(img.height * ratio)
    ws.add_image(img, f"G{row}")
    ws.cell(row=row, column=7, value=None)
    ws.row_dimensions[row].height = 66
    return True


def main() -> None:
    wb = load_workbook(PATH)
    ws = wb["List Barang"]
    style_row = ws.max_row

    # Pasang foto ke 41 item baru yang sudah ada.
    for row in range(2, ws.max_row + 1):
        nama = ws.cell(row=row, column=3).value
        if nama in FOTO:
            _add_image(ws, row, FOTO[nama])

    # Tambahkan item baru dari foto yang belum masuk list.
    last = ws.max_row
    existing_nos = [
        int(c.value) for c in ws["A"] if isinstance(c.value, (int, float))
    ]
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
        if not _add_image(ws, r, file):
            ws.cell(row=r, column=7, value="Foto menyusul")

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

    if "Referensi" in wb.sheetnames:
        ref = wb["Referensi"]
        ref.delete_rows(1, ref.max_row)
        ref["A1"] = "Kategori Barang"
        ref["B1"] = "Unit"
        for i, value in enumerate(KATEGORI, start=2):
            ref.cell(row=i, column=1, value=value)
        for i, value in enumerate(UNIT, start=2):
            ref.cell(row=i, column=2, value=value)

    try:
        wb.save(PATH)
        print(f"Output: {PATH}")
    except PermissionError:
        alt = PATH.with_name(PATH.stem + "_updated.xlsx")
        wb.save(alt)
        print(f"File asli terkunci. Output: {alt}")
    print(f"Total baris: {new_last}; foto: {len(ws._images)}")


if __name__ == "__main__":
    main()
