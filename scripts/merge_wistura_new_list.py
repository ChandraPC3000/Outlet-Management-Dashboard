"""Merge list inventaris Wistura terbaru ke file yang sudah ada.

Aturan:
- Nama yang sama/mirip -> update Qty/Unit/Exp, bukan tambah baris baru.
- Nama baru -> tambah baris.
- Foto lama tidak dihapus.
"""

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
    "Plastik", "Dirigen", "Pak", "Krat",
]

# nama existing -> (qty, unit, exp, keterangan opsional)
UPDATES = {
    "AMDK": (356, "Krat", date(2027, 8, 23), "Air mineral kemasan; 1 krat 24 pcs."),
    "Botol Plastik Bright": (13, "Pack", None, None),
    "Cup Bright": (13, "Box", None, None),
    "Tusuk Sate": (5, "Pack", None, None),
    "Kotak Makanan Mika Plastik": (1, "Box", None, None),
    "Electric Deep Fryer": (2, "Set", None, None),
    "Panci Steamer Stainless Steel": (5, "Pcs", None, None),
    "Sapu": (3, "Pcs", None, None),
    "Tisu Jolly Dapur": (1, "Box", None, None),
    "Tong Sampah Plastik": (4, "Pcs", None, None),
    "Kipas Angin Cosmos": (3, "Unit", None, None),
    "Panci Stainless Steel Besar": (3, "Unit", None, None),
    "Food Tray": (8, "Pcs", None, None),
    "Tempat Es Buah": (4, "Pcs", None, None),
    "Cetakan Es": (1, "Box", None, None),
}

NEW = [
    ("Premium Food Pack Model 1", "Kemasan", 26, "Pack", "Kemasan makanan premium model 1."),
    ("Premium Food Pack Model 2", "Kemasan", 7, "Pack", "Kemasan makanan premium model 2."),
    ("Tusuk Gigi", "Kemasan", 10, "Pack", "Tusuk gigi untuk layanan pelanggan."),
    ("Sedotan Coffee Hot", "Kemasan", 3, "Pack", "Sedotan untuk minuman panas."),
    ("Cup Kecil", "Kemasan", 9, "Box", "Cup kecil untuk minuman."),
    ("Tutup Kukusan", "Peralatan", 14, "Pcs", "Tutup kukusan stainless."),
    ("Sumpit", "Kemasan", 1, "Box", "Sumpit untuk layanan pelanggan."),
    ("Thermal Pack", "Kemasan", 1, "Box", "Thermal pack untuk menjaga suhu makanan."),
    ("Kresek", "Kemasan", 3, "Pack", "Kantong kresek untuk belanja pelanggan."),
    ("Sendok", "Kemasan", 1, "Box", "Sendok plastik untuk layanan pelanggan."),
    ("Wastafel", "Peralatan", 1, "Set", "Wastafel untuk area cuci tangan."),
    ("Prasmanan", "Peralatan", 1, "Set", "Peralatan prasmanan untuk penyajian."),
    ("Printer", "Perlengkapan", 1, "Set", "Printer untuk administrasi outlet."),
    ("Cup 1000ml", "Kemasan", 5, "Box", "Cup 1000 ml untuk kemasan makanan/minuman."),
    ("Kompor Induksi Portable", "Peralatan", 2, "Pcs", "Kompor induksi portable untuk operasional."),
    ("Penanak Nasi", "Peralatan", 3, "Pcs", "Penanak nasi untuk produksi."),
    ("Ember", "Peralatan", 3, "Pcs", "Ember untuk kebutuhan produksi."),
    ("Wajan Besar", "Peralatan", 2, "Pcs", "Wajan besar untuk produksi."),
    ("Ember Stainless", "Peralatan", 2, "Pcs", "Ember stainless untuk produksi."),
    ("Etalase", "Peralatan", 3, "Pcs", "Etalase untuk display produk."),
    ("Container Box", "Kemasan", 31, "Pcs", "Container box untuk penyimpanan/kemasan."),
    ("Meja Stainless", "Peralatan", 8, "Pcs", "Meja stainless untuk area produksi."),
    ("Tenda Lipat", "Perlengkapan", 2, "Pcs", "Tenda lipat untuk area outlet/event."),
    ("Wajan Kecil", "Peralatan", 5, "Pcs", "Wajan kecil untuk produksi."),
    ("Penyikat", "Kebersihan", 2, "Pcs", "Sikat untuk kebersihan area."),
    ("Pel", "Kebersihan", 2, "Pcs", "Pel untuk kebersihan lantai."),
    ("Troli", "Peralatan", 3, "Pcs", "Troli untuk handling barang."),
    ("Box Asongan", "Kemasan", 5, "Pcs", "Box asongan untuk display/penjualan."),
]


def main() -> None:
    wb = load_workbook(PATH)
    ws = wb["List Barang"]

    # Update item existing.
    for row in range(2, ws.max_row + 1):
        nama = ws.cell(row=row, column=3).value
        if nama in UPDATES:
            qty, unit, exp, ket = UPDATES[nama]
            ws.cell(row=row, column=4, value=qty)
            ws.cell(row=row, column=5, value=unit)
            if exp is not None:
                cell = ws.cell(row=row, column=6, value=exp)
                cell.number_format = "dd-mmm-yyyy"
            if ket:
                ws.cell(row=row, column=8, value=ket)

    # Tambah item baru.
    last = ws.max_row
    style_row = last
    existing_nos = [int(c.value) for c in ws["A"] if isinstance(c.value, (int, float))]
    next_no = max(existing_nos) + 1 if existing_nos else 1

    for i, (nama, kategori, qty, unit, ket) in enumerate(NEW, start=1):
        r = last + i
        for c in range(1, 9):
            ws.cell(row=r, column=c)._style = copy(ws.cell(row=style_row, column=c)._style)
        ws.cell(row=r, column=1, value=next_no + i - 1)
        ws.cell(row=r, column=2, value=kategori)
        ws.cell(row=r, column=3, value=nama)
        ws.cell(row=r, column=4, value=qty)
        ws.cell(row=r, column=5, value=unit)
        ws.cell(row=r, column=7, value="Foto menyusul")
        ws.cell(row=r, column=8, value=ket)
        ws.row_dimensions[r].height = 60
        for c in range(1, 9):
            ws.cell(row=r, column=c).alignment = Alignment(
                horizontal="center" if c in (1, 4, 5, 6, 7) else "left",
                vertical="center",
                wrap_text=True,
            )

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
        print(f"File terkunci. Output: {alt}")
    print(f"Total baris: {new_last}; update: {len(UPDATES)}; baru: {len(NEW)}")


if __name__ == "__main__":
    main()
