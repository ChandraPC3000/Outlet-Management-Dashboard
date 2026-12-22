"""Perkaya `Data/web_kemitraan_lahan.csv` dengan harga sewa & atribut lokasi.

Sumber: `List Kebutuhan Data Kajian NFR EBT.xlsx` sheet `Master Data`
(header di baris ke-4). Kolom harga sewa ditambahkan agar halaman
Benchmark Harga Sewa bisa memakai data Web Kemitraan tanpa mengubah
sembilan kolom lama yang sudah dipakai halaman lain.

Contoh:
    python scripts/enrich_web_kemitraan.py --source "F:\\List Kebutuhan Data Kajian NFR EBT.xlsx"
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "Data" / "web_kemitraan_lahan.csv"
DEFAULT_SOURCE = Path(r"F:\List Kebutuhan Data Kajian NFR EBT.xlsx")
KOLOM_BARU = ["Harga Sewa (Rp)", "Tipe SPBU", "Kelas SPBU", "Road Type", "SES"]


def _normalise_id(series: pd.Series) -> pd.Series:
    return series.astype("string").str.replace(r"\.0$", "", regex=True).str.strip()


def perkaya(source: Path, out: Path) -> pd.DataFrame:
    lama = pd.read_csv(out, dtype={"No SPBU": str})
    mentah = pd.read_excel(source, sheet_name="Master Data", header=3).dropna(how="all")
    mentah = mentah.loc[:, ~mentah.columns.astype(str).str.startswith("Unnamed")]
    mentah.columns = [str(c).strip() for c in mentah.columns]

    if len(lama) != len(mentah):
        raise ValueError(f"Jumlah baris beda: CSV {len(lama)} vs Master Data {len(mentah)}")

    kunci_lama = list(zip(_normalise_id(lama["No SPBU"]), lama["Kode Lahan"].astype(str).str.strip()))
    kunci_mentah = list(zip(_normalise_id(mentah["No SPBU"]), mentah["Kode Lahan"].astype(str).str.strip()))
    if kunci_lama != kunci_mentah:
        raise ValueError("Urutan/kunci baris CSV dan Master Data tidak sama; periksa ulang sebelum menimpa.")

    hasil = lama.copy()
    hasil["Harga Sewa (Rp)"] = pd.to_numeric(mentah["Harga Sewa (Rp)"], errors="coerce").fillna(0).round(0).astype("int64")
    for kolom in ("Tipe SPBU", "Kelas SPBU", "Road Type", "SES"):
        if kolom in mentah.columns:
            nilai = mentah[kolom].astype("string").str.strip()
            hasil[kolom] = nilai.mask(nilai.eq("") | nilai.eq("-"), pd.NA)
        else:
            hasil[kolom] = pd.NA

    hasil.to_csv(out, index=False, encoding="utf-8")
    return hasil


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    hasil = perkaya(args.source, args.out)
    print(f"OK: {args.out} -> {len(hasil)} baris, {len(hasil.columns)} kolom")
    print(hasil[["No SPBU", "Kode Lahan", "Luas (M2)", *KOLOM_BARU]].head(3).to_string(index=False))
    print("Harga Sewa > 0:", int((hasil["Harga Sewa (Rp)"] > 0).sum()))


if __name__ == "__main__":
    main()
