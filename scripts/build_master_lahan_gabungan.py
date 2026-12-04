"""Gabungkan Master Lahan terbaru dengan baris Tersewa dari snapshot November.

Latar belakang:
  File `NFR Master Lahan 03-December-2026.xlsx` hanya memuat lahan berstatus
  `Tersedia` (5.837 baris). Agar Occupancy Rate tetap bisa dihitung, baris
  `Tersewa` diambil dari snapshot penuh terakhir (09-November-2026).

Aturan gabung:
  - Semua baris file utama (Desember) dipakai apa adanya.
  - Baris `Tersewa` dari snapshot November ditambahkan hanya jika
    (No SPBU, Kode Lahan) belum ada di file utama. Jika sudah ada, file utama
    dianggap lebih baru (mis. lahan yang tadinya tersewa kini tersedia).

Output:
  Data/nfr_master_lahan_gabungan.xlsx

Jalankan:
  python scripts/build_master_lahan_gabungan.py
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.config import DATA_DIR, _tanggal_dari_nama  # noqa: E402

REFERENCE_DIR = DATA_DIR / "reference"
SUMBER_TERSEWA = REFERENCE_DIR / "NFR Master Lahan 09-November-2026.xlsx"
OUTPUT = DATA_DIR / "nfr_master_lahan_gabungan.xlsx"
POLA_UTAMA = "NFR Master Lahan *.xlsx"


def _pilih_utama(folder: Path = DATA_DIR) -> Path:
    kandidat = [
        p
        for p in folder.glob(POLA_UTAMA)
        if p.is_file() and _tanggal_dari_nama(p) is not None
    ]
    if not kandidat:
        raise SystemExit(f"Tidak menemukan '{POLA_UTAMA}' di {folder}.")
    return max(kandidat, key=lambda p: (_tanggal_dari_nama(p) or date.min, p.name))


def _kunci(df: pd.DataFrame) -> pd.Series:
    spbu = df["No SPBU"].astype("string").str.strip().fillna("")
    lahan = df["Kode Lahan"].astype("string").str.strip().fillna("")
    return spbu + "|" + lahan


def gabungkan(utama: Path, tersewa: Path) -> pd.DataFrame:
    df_utama = pd.read_excel(utama, engine="openpyxl")
    df_nov = pd.read_excel(tersewa, engine="openpyxl")

    df_nov.columns = [str(c).strip() for c in df_nov.columns]
    df_utama.columns = [str(c).strip() for c in df_utama.columns]

    hanya_tersewa = df_nov[
        df_nov["Status Sewa"].astype("string").str.strip().eq("Tersewa")
    ].copy()

    kunci_utama = set(_kunci(df_utama))
    kunci_nov = _kunci(hanya_tersewa)
    tambahan = hanya_tersewa.loc[~kunci_nov.isin(kunci_utama)].copy()

    hasil = pd.concat([df_utama, tambahan], ignore_index=True)
    hasil = hasil.sort_values(["No SPBU", "Kode Lahan"], kind="stable").reset_index(drop=True)
    return hasil


def main(
    utama: Path | None = None,
    tersewa: Path = SUMBER_TERSEWA,
    output: Path = OUTPUT,
) -> Path:
    utama = utama or _pilih_utama()
    if not utama.exists():
        raise SystemExit(f"File utama tidak ditemukan: {utama}")
    if not tersewa.exists():
        raise SystemExit(
            f"File sumber Tersewa tidak ditemukan: {tersewa}. "
            "Letakkan snapshot November di Data/reference/."
        )

    df = gabungkan(utama, tersewa)
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output, index=False, sheet_name="NFR Master Lahan", engine="openpyxl")

    tersewa_jumlah = int(df["Status Sewa"].astype("string").str.strip().eq("Tersewa").sum())
    tersedia_jumlah = int(df["Status Sewa"].astype("string").str.strip().eq("Tersedia").sum())
    print(f"Utama        : {utama.name} ({len(df) - tersewa_jumlah - tersedia_jumlah:,} baris lain)")
    print(f"Tersewa      : {tersewa_jumlah:,} baris")
    print(f"Tersedia     : {tersedia_jumlah:,} baris")
    print(f"Total baris  : {len(df):,} | SPBU: {df['No SPBU'].nunique():,}")
    print(f"Output       : {output} ({output.stat().st_size / 1e6:.2f} MB)")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--utama", type=Path, default=None)
    parser.add_argument("--tersewa", type=Path, default=SUMBER_TERSEWA)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    main(utama=args.utama, tersewa=args.tersewa, output=args.output)
