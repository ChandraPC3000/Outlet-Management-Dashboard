"""Tambah item inventaris baru ke List Barang Wistura tanpa menghapus foto lama."""

from __future__ import annotations

from copy import copy
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation

PATH = Path(r"F:/2026_12 List Barang di Wistura (1).xlsx")

KATEGORI = [
    "Makanan", "Minuman", "Bahan Baku", "Peralatan", "Kemasan",
    "Kebersihan", "Gas", "Perlengkapan",
]
UNIT = [
    "Pcs", "Pack", "Dus", "Box", "Kg", "Liter", "Botol", "Kaleng",
    "Roll", "Unit", "Set", "Tabung", "Paket", "Karung", "Kardus",
    "Plastik", "Dirigen", "Pak",
]

# nama, kategori, qty, unit, exp, keterangan
ITEMS = [
    ("Cheese Sauce", "Bahan Baku", 72, "Pack", date(2026, 9, 30), "3 box x 24 pack; 1 box 23 pcs; exp Sep 2026"),
    ("Nestle Carnation", "Bahan Baku", 96, "Kaleng", date(2026, 9, 30), "2 box x 48 can; 1 box opened; exp Sep 2026"),
    ("Tepung Bumbu Ayam Sachet", "Bahan Baku", 1, "Pack", date(2027, 6, 30), "Sachet; exp Juni 2027"),
    ("Tepung Ayam Goreng Krispi", "Bahan Baku", 1, "Karung", date(2027, 7, 31), "Plastik besar; 1 karung; exp Juli 2027"),
    ("Paket Tepung Ayam", "Bahan Baku", 1, "Kardus", date(2027, 7, 31), "Plastik besar; 1 kardus; exp Juli 2027"),
    ("Teh Pak Kecil", "Bahan Baku", 1, "Box", date(2027, 11, 30), "1 box sterofoam; exp Nov 2027"),
    ("Teh Tong Dji Jasmine", "Bahan Baku", 1, "Box", date(2028, 4, 30), "1 box sterofoam kecil; exp April 2028"),
    ("Kosena Jelly Cendol", "Bahan Baku", 180, "Pack", date(2027, 2, 28), "9 box x 20 pak; exp Feb 2027"),
    ("Brown Sugar Jelly", "Bahan Baku", 20, "Pack", date(2027, 1, 31), "2 box x 10; 1 box opened; exp Jan 2027"),
    ("Brams Basil", "Bahan Baku", 1, "Plastik", date(2027, 8, 31), "1 plastik; exp Aug 2027"),
    ("Thyme", "Bahan Baku", 1, "Botol", date(2027, 12, 31), "1 botol; exp Dec 2027"),
    ("Ginger Powder", "Bahan Baku", 2, "Botol", date(2027, 12, 31), "2 botol; exp Dec 2027"),
    ("Garlic Powder", "Bahan Baku", 2, "Botol", date(2027, 12, 31), "2 botol; exp Dec 2027"),
    ("Paprika Powder", "Bahan Baku", 1, "Botol", date(2027, 12, 31), "1 botol; exp Dec 2027"),
    ("Oregano Non Brand", "Bahan Baku", 5, "Plastik", date(2027, 12, 31), "5 plastik; non brand; exp Dec 2027"),
    ("Garlic Oil", "Bahan Baku", 2, "Box", date(2027, 3, 31), "2 box; isi botol per box belum dirinci; exp Mar 2027"),
    ("Jays Garlic", "Bahan Baku", 5, "Botol", date(2027, 4, 30), "5 botol; exp Apr 2027"),
    ("Jays Thyme", "Bahan Baku", 6, "Botol", date(2027, 5, 31), "6 botol (5 + 1); exp Mei 2027"),
    ("Jackfruit Jelly", "Bahan Baku", 18, "Pack", date(2027, 2, 28), "3 box x 6; exp Feb 2027"),
    ("Palmfita Deep Frying Fat", "Bahan Baku", 3, "Box", None, "3 box; exp belum dicantumkan"),
    ("Frieste Hazelnut Syrup", "Bahan Baku", 1, "Botol", date(2027, 7, 31), "1 botol; exp 07/2027"),
    ("Frieste French Mocca Syrup", "Bahan Baku", 3, "Botol", date(2027, 4, 30), "3 botol; exp 04/2027"),
    ("Mysterious Substance (Aren Syrup?)", "Bahan Baku", 3, "Dirigen", None, "3 dirigen; cek label/exp"),
    ("Euro Gourmet Mayonaise", "Bahan Baku", 48, "Pack", date(2027, 2, 28), "4 box x 12 pack; exp 02/2027"),
    ("Coffee Beans Non Brand", "Bahan Baku", 12, "Pack", date(2027, 3, 31), "6 pack + 6 pack; exp 03/2027"),
    ("Euro Gourmet Saus Sambal Extra Pedas", "Bahan Baku", 18, "Pcs", date(2027, 2, 28), "1 box isi 12 + 1 opened isi 6 = 18 pcs; exp 02/2027"),
    ("Celery Powder Granology", "Bahan Baku", 2, "Plastik", date(2027, 12, 31), "2 plastik; exp 12/2027"),
    ("Food Republic Onion Powder", "Bahan Baku", 2, "Kg", date(2027, 10, 31), "2 kg; exp 10/2027"),
    ("Paprika Non Brand New", "Bahan Baku", 1, "Plastik", date(2027, 12, 31), "1 plastik; new; exp 12/27"),
    ("Onion Powder Granology", "Bahan Baku", 1, "Plastik", date(2027, 12, 31), "1 plastik; exp 12/27"),
    ("Maxcreamer", "Bahan Baku", 5, "Box", date(2027, 8, 31), "5 box; exp 08/2027"),
    ("Gula Pasir Sachet", "Bahan Baku", 4.5, "Pak", None, "4,5 pak; exp belum dicantumkan"),
    ("Ladaku 250 gr", "Bahan Baku", 1, "Pcs", None, "250 gr; exp belum dicantumkan"),
    ("Garam Dapur Dolphin", "Bahan Baku", 7, "Pak", None, "7 pak; exp belum dicantumkan"),
    ("Jays Mustard Ground", "Bahan Baku", 3, "Botol", date(2027, 9, 30), "3 botol; exp 09/27"),
    ("Jays Fennel Ground", "Bahan Baku", 1, "Botol", date(2026, 11, 30), "1 botol; exp 11/26"),
    ("Golden Brown Vanilla", "Bahan Baku", 1, "Botol", date(2027, 12, 31), "1 botol; exp 12/27"),
    ("Kikkoman Katsu Sauce", "Bahan Baku", 2, "Botol", date(2026, 11, 30), "2 botol; exp 11/26"),
    ("Tisu Jolly Dapur", "Kebersihan", 15, "Pak", None, "15 pak"),
    ("Gas Pink", "Gas", 6, "Tabung", None, "6 tabung"),
    ("Spork", "Kemasan", 18, "Pak", None, "18 pak"),
]


def main() -> None:
    wb = load_workbook(PATH)
    ws = wb["List Barang"]
    last = ws.max_row
    style_row = last
    existing_nos = [
        int(cell.value)
        for cell in ws["A"]
        if isinstance(cell.value, (int, float))
    ]
    next_no = max(existing_nos) + 1 if existing_nos else 1

    for i, (nama, kategori, qty, unit, exp, ket) in enumerate(ITEMS, start=1):
        r = last + i
        for c in range(1, 9):
            ws.cell(row=r, column=c)._style = copy(ws.cell(row=style_row, column=c)._style)
        ws.cell(row=r, column=1, value=next_no + i - 1)
        ws.cell(row=r, column=2, value=kategori)
        ws.cell(row=r, column=3, value=nama)
        ws.cell(row=r, column=4, value=qty)
        ws.cell(row=r, column=5, value=unit)
        if exp is not None:
            cell = ws.cell(row=r, column=6, value=exp)
            cell.number_format = "dd-mmm-yyyy"
        ws.cell(row=r, column=7, value="Foto menyusul")
        ws.cell(row=r, column=8, value=ket)
        ws.row_dimensions[r].height = 60
        for c in range(1, 9):
            ws.cell(row=r, column=c).alignment = Alignment(
                horizontal="center" if c in (1, 4, 5, 6, 7) else "left",
                vertical="center",
                wrap_text=True,
            )

    new_last = last + len(ITEMS)

    # Ganti validasi agar mencakup baris baru.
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
    print(f"Item baru: {len(ITEMS)}; total baris: {new_last}")


if __name__ == "__main__":
    main()
