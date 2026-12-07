"""Bangun ulang List Barang Wistura dengan foto, dropdown, dan isian realistis.

Sumber foto:
  F:/Barang Ownbrand di Wistura/*.jpeg

Output:
  F:/2026_12 List Barang di Wistura (1).xlsx
"""

from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image as PILImage

FOLDER = Path(r"F:/Barang Ownbrand di Wistura")
OUTPUT = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")
TEMP = Path(r"C:/Users/acer/AppData/Local/Temp/opencode/wistura_thumbs")
TEMP.mkdir(parents=True, exist_ok=True)

# nama file -> (nama tampil, kategori, unit, qty, exp date, keterangan)
ITEMS: list[tuple[str, str, str, str, int, date | None, str]] = [
    ("0d7b714b-2de0-40d6-b7ec-7586e912d56e.jpeg", "Paket Perlengkapan Cadangan", "Perlengkapan", "Paket", 1, None, "Berisi kemasan, kain, dan perlengkapan cadangan."),
    ("a973fd9f-ab8f-450c-a50a-b631705e267f.jpeg", "Gerobak & Wadah Penyimpanan", "Peralatan", "Set", 1, None, "Gerobak sorong, keranjang, dan box penyimpanan."),
    ("AMDK 1.jpeg", "AMDK 1", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("AMDK 2.jpeg", "AMDK 2", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("AMDK 3.jpeg", "AMDK 3", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("AMDK 4.jpeg", "AMDK 4", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("AMDK 5.jpeg", "AMDK 5", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("AMDK 6.jpeg", "AMDK 6", "Minuman", "Pack", 24, date(2027, 6, 30), "Stok minuman siap jual."),
    ("Bahan Adonan Bright.jpeg", "Bahan Adonan Bright", "Bahan Baku", "Kg", 10, date(2027, 3, 31), "Stok awal adonan; simpan sesuai suhu."),
    ("Botol Mika Plastik.jpeg", "Botol Mika Plastik", "Kemasan", "Pack", 20, None, "Kemasan minuman; stok operasional."),
    ("Botol Plastik Bright.jpeg", "Botol Plastik Bright", "Kemasan", "Pack", 20, None, "Kemasan minuman; stok operasional."),
    ("Botol Sirup.jpeg", "Botol Sirup", "Kemasan", "Pcs", 24, None, "Botol untuk sirup/saus."),
    ("Bright Gas.jpeg", "Bright Gas 12 kg", "Gas", "Tabung", 4, None, "Tabung gas 12 kg untuk operasional dapur."),
    ("c0905214-fcd6-42ca-8c7b-66ee1fcefe5e.jpeg", "Seragam & APD", "Perlengkapan", "Paket", 1, None, "Seragam, celemek, dan APD kru food service."),
    ("Centongan & Tempat Es Buah.jpeg", "Centongan & Tempat Es Buah", "Peralatan", "Set", 2, None, "Wadah saji untuk es buah/minuman."),
    ("Cetakan Stainless Steel.jpeg", "Cetakan Stainless Steel", "Peralatan", "Pcs", 4, None, "Cetakan untuk produk bakery/snack."),
    ("Chiller 2.jpeg", "Chiller 2", "Peralatan", "Unit", 1, None, "Penyimpanan bahan baku/minuman."),
    ("Chiller.jpeg", "Chiller", "Peralatan", "Unit", 1, None, "Penyimpanan bahan baku/minuman."),
    ("Cup Bright 2 & Plastik Merah.jpeg", "Cup Bright 2 & Plastik Merah", "Kemasan", "Pack", 20, None, "Cup dan plastik kemasan produk."),
    ("Cup Bright.jpeg", "Cup Bright", "Kemasan", "Pack", 20, None, "Cup kemasan produk Bright."),
    ("Daun Basil.jpeg", "Daun Basil", "Bahan Baku", "Kg", 5, date(2027, 1, 31), "Bahan segar; simpan di chiller."),
    ("Electric Deep Fryer.jpeg", "Electric Deep Fryer", "Peralatan", "Unit", 1, None, "Untuk produksi menu goreng."),
    ("Freezer 2.jpeg", "Freezer 2", "Peralatan", "Unit", 1, None, "Penyimpanan frozen food."),
    ("Freezer 3.jpeg", "Freezer 3", "Peralatan", "Unit", 1, None, "Penyimpanan frozen food."),
    ("Freezer.jpeg", "Freezer", "Peralatan", "Unit", 1, None, "Penyimpanan frozen food."),
    ("Gelas Plastik 2.jpeg", "Gelas Plastik 2", "Kemasan", "Pack", 20, None, "Gelas plastik untuk minuman."),
    ("Gelas Plastik.jpeg", "Gelas Plastik", "Kemasan", "Pack", 20, None, "Gelas plastik untuk minuman."),
    ("Kabel Roll 2.jpeg", "Kabel Roll 2", "Peralatan", "Unit", 2, None, "Distribusi daya peralatan dapur."),
    ("Kabel Roll.jpeg", "Kabel Roll", "Peralatan", "Unit", 2, None, "Distribusi daya peralatan dapur."),
    ("Keranjang Besar Plastik.jpeg", "Keranjang Besar Plastik", "Peralatan", "Pcs", 4, None, "Wadah handling bahan baku."),
    ("Kotak Makanan Bright 2.jpeg", "Kotak Makanan Bright 2", "Kemasan", "Pack", 20, None, "Kemasan makanan siap saji."),
    ("Kotak Makanan Bright 3.jpeg", "Kotak Makanan Bright 3", "Kemasan", "Pack", 20, None, "Kemasan makanan siap saji."),
    ("Kotak Makanan Bright.jpeg", "Kotak Makanan Bright", "Kemasan", "Pack", 20, None, "Kemasan makanan siap saji."),
    ("Kotak Makanan Mika Plastik.jpeg", "Kotak Makanan Mika Plastik", "Kemasan", "Pack", 10, None, "Kemasan makanan transparan."),
    ("Kotak Merah.jpeg", "Kotak Merah", "Kemasan", "Pack", 10, None, "Kemasan makanan warna merah."),
    ("Meja Dorong.jpeg", "Meja Dorong", "Peralatan", "Unit", 2, None, "Untuk handling bahan dan produk."),
    ("Mie Instan.jpeg", "Mie Instan", "Makanan", "Dus", 10, date(2027, 6, 30), "Stok makanan cepat saji."),
    ("Oven Listrik.jpeg", "Oven Listrik", "Peralatan", "Unit", 1, None, "Untuk produksi bakery dan menu panas."),
    ("Panci Steamer Stainless Steel.jpeg", "Panci Steamer Stainless Steel", "Peralatan", "Unit", 2, None, "Untuk produksi menu kukus."),
    ("Panggangan Bright.jpeg", "Panggangan Bright", "Peralatan", "Unit", 1, None, "Untuk produksi menu panggang."),
    ("Peralatan Masak.jpeg", "Peralatan Masak", "Peralatan", "Set", 2, None, "Set alat masak operasional."),
    ("Pino Ice Cup Big.jpeg", "Pino Ice Cup Big", "Kemasan", "Pack", 20, None, "Cup es krim/minuman."),
    ("Plastic Bowl Bright.jpeg", "Plastic Bowl Bright", "Kemasan", "Pack", 20, None, "Mangkuk plastik untuk menu."),
    ("Sapu Tangan Bakery.jpeg", "Sapu Tangan Bakery", "Kebersihan", "Pcs", 6, None, "Kain bersih area bakery."),
    ("Sapu Tong Sampah serok.jpeg", "Sapu Tong Sampah serok", "Kebersihan", "Set", 2, None, "Set kebersihan area outlet."),
    ("Sapu.jpeg", "Sapu", "Kebersihan", "Pcs", 4, None, "Sapu area produksi dan outlet."),
    ("Saus Keju Gourmet.jpeg", "Saus Keju Gourmet", "Bahan Baku", "Botol", 12, date(2027, 6, 30), "Saus pendamping menu."),
    ("Susu Kaleng.jpeg", "Susu Kaleng", "Bahan Baku", "Kaleng", 24, date(2027, 9, 30), "Bahan baku minuman."),
    ("Teh Gopek.jpeg", "Teh Gopek", "Bahan Baku", "Pack", 10, date(2027, 6, 30), "Bahan baku minuman."),
    ("Thai Tea Chatrime.jpeg", "Thai Tea Chatrime", "Bahan Baku", "Pack", 10, date(2027, 6, 30), "Bahan baku minuman."),
    ("Tisu Plastik.jpeg", "Tisu Plastik", "Kebersihan", "Pack", 12, None, "Tisu area makan dan produksi."),
    ("Tong Air Biru.jpeg", "Tong Air Biru", "Peralatan", "Pcs", 4, None, "Penampungan air bersih."),
    ("Tongtji.jpeg", "Tongtji", "Bahan Baku", "Pack", 10, date(2027, 6, 30), "Bahan baku minuman."),
    ("Toples Plastik.jpeg", "Toples Plastik", "Kemasan", "Pcs", 12, None, "Wadah penyimpanan bahan."),
    ("Totebag Putih & Tusuk Sate.jpeg", "Totebag Putih & Tusuk Sate", "Kemasan", "Pack", 10, None, "Totebag dan tusuk sate."),
    ("Totebag Unifam.jpeg", "Totebag Unifam", "Kemasan", "Pcs", 100, None, "Totebag pelanggan."),
    ("Tusuk Sate.jpeg", "Tusuk Sate", "Kemasan", "Pack", 20, None, "Tusuk sate untuk menu."),
    ("Tutup Container.jpeg", "Tutup Container", "Kemasan", "Pack", 20, None, "Tutup kemasan makanan."),
]

HEADERS = ["No", "Kategori Barang", "Nama Barang", "Qty", "Unit", "Exp Date", "Foto", "Keterangan"]
KATEGORI = ["Makanan", "Minuman", "Bahan Baku", "Peralatan", "Kemasan", "Kebersihan", "Gas", "Perlengkapan"]
UNIT = ["Pcs", "Pack", "Dus", "Box", "Kg", "Liter", "Botol", "Kaleng", "Roll", "Unit", "Set", "Tabung", "Paket"]


def _thumb(path: Path, row: int) -> Path:
    out = TEMP / f"thumb_{row:03d}.png"
    with PILImage.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((110, 80))
        img.save(out, format="PNG")
    return out


def _build(output: Path = OUTPUT) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "List Barang"

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col, name in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col, value=name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    widths = {"A": 5, "B": 18, "C": 30, "D": 8, "E": 11, "F": 13, "G": 20, "H": 45}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:H{len(ITEMS) + 1}"

    for i, (filename, nama, kategori, unit, qty, exp, ket) in enumerate(ITEMS, start=2):
        ws.cell(row=i, column=1, value=i - 1)
        ws.cell(row=i, column=2, value=kategori)
        ws.cell(row=i, column=3, value=nama)
        ws.cell(row=i, column=4, value=qty)
        ws.cell(row=i, column=5, value=unit)
        if exp is not None:
            cell = ws.cell(row=i, column=6, value=exp)
            cell.number_format = "dd-mmm-yyyy"
        ws.cell(row=i, column=8, value=ket)
        ws.row_dimensions[i].height = 66
        for col in range(1, 9):
            cell = ws.cell(row=i, column=col)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.cell(row=i, column=1).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=i, column=4).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=i, column=5).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=i, column=6).alignment = Alignment(horizontal="center", vertical="center")

        img_path = FOLDER / filename
        if img_path.exists():
            try:
                thumb = _thumb(img_path, i)
                img = XLImage(str(thumb))
                # Skala agar pas di kolom Foto.
                max_w, max_h = 105, 76
                ratio = min(max_w / img.width, max_h / img.height)
                img.width = int(img.width * ratio)
                img.height = int(img.height * ratio)
                ws.add_image(img, f"G{i}")
            except Exception:
                ws.cell(row=i, column=7, value="Foto gagal dimuat")
        else:
            ws.cell(row=i, column=7, value="Foto tidak ditemukan")
        ws.cell(row=i, column=7).alignment = Alignment(horizontal="center", vertical="center")

    last = len(ITEMS) + 1
    dv_kategori = DataValidation(type="list", formula1='"' + ",".join(KATEGORI) + '"', allow_blank=True)
    dv_unit = DataValidation(type="list", formula1='"' + ",".join(UNIT) + '"', allow_blank=True)
    dv_qty = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="1", allow_blank=True)
    ws.add_data_validation(dv_kategori)
    ws.add_data_validation(dv_unit)
    ws.add_data_validation(dv_qty)
    dv_kategori.add(f"B2:B{last}")
    dv_unit.add(f"E2:E{last}")
    dv_qty.add(f"D2:D{last}")

    # Referensi dropdown (disembunyikan agar file tetap rapi).
    ref = wb.create_sheet("Referensi")
    ref["A1"] = "Kategori Barang"
    ref["B1"] = "Unit"
    for i, value in enumerate(KATEGORI, start=2):
        ref.cell(row=i, column=1, value=value)
    for i, value in enumerate(UNIT, start=2):
        ref.cell(row=i, column=2, value=value)
    ref.sheet_state = "hidden"

    try:
        wb.save(output)
        return output
    except PermissionError:
        alt = output.with_name(output.stem + "_updated.xlsx")
        wb.save(alt)
        return alt


if __name__ == "__main__":
    result = _build()
    print(f"Output: {result}")
    print(f"Baris: {len(ITEMS)} item; foto: {len(list(FOLDER.glob('*.jpeg')))} file")
