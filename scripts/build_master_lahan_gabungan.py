"""Bangun Master Lahan gabungan untuk dashboard.

Sumber (prioritas):
  1. `AgentLand.xls` — database lahan backend terbaru (LandCode, NomorAgen,
     StatusRental, StatusApproval, tenant, tanggal, luas).
  2. `NFR Master Lahan <tanggal>.xlsx` terbaru — dipakai untuk kode lahan yang
     belum ada di AgentLand.
  3. Snapshot `Data/reference/NFR Master Lahan 09-November-2026.xlsx` — baris
     `Tersewa` untuk kode lahan yang belum tercakup AgentLand maupun master
     terbaru.

Aturan:
  - AgentLand di-dedup per `LandCode`, memakai `IdAgentLand_PK` terbesar
    (record terbaru). Hanya status `Tersewa`/`Tersedia` yang dipakai.
  - File master terbaru hanya menyumbang baris yang `Kode Lahan`-nya tidak ada
    di AgentLand.
  - Baris `Tersewa` November hanya ditambahkan jika kodenya belum ada di
    AgentLand dan belum ada di master terbaru.

Output:
  Data/nfr_master_lahan_gabungan.xlsx

Jalankan:
  python scripts/build_master_lahan_gabungan.py
  python scripts/build_master_lahan_gabungan.py --agentland "F:/AgentLand.xls"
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
SUMBER_AGENTLAND = Path("F:/AgentLand.xls")
OUTPUT = DATA_DIR / "nfr_master_lahan_gabungan.xlsx"
POLA_UTAMA = "NFR Master Lahan *.xlsx"
STATUS_DIPAKAI = ("Tersewa", "Tersedia")
KOLOM_STANDAR = [
    "No SPBU",
    "Kode Lahan",
    "Luas (M2)",
    "Harga (Rp)",
    "Tenant",
    "Tanggal Mulai Sewa",
    "Tanggal Berakhir Sewa",
    "Harga Sewa (Rp)",
    "Status Sewa",
    "Status Approval",
]


def _pilih_utama(folder: Path = DATA_DIR) -> Path:
    kandidat = [
        p
        for p in folder.glob(POLA_UTAMA)
        if p.is_file() and _tanggal_dari_nama(p) is not None
    ]
    if not kandidat:
        raise SystemExit(f"Tidak menemukan '{POLA_UTAMA}' di {folder}.")
    return max(kandidat, key=lambda p: (_tanggal_dari_nama(p) or date.min, p.name))


def _kunci(df: pd.DataFrame, kolom: str) -> pd.Series:
    return df[kolom].astype("string").str.strip().fillna("")


def baca_agentland(path: Path) -> pd.DataFrame:
    """Ambil satu baris terbaru per LandCode dari AgentLand."""
    df = pd.read_excel(path, engine="xlrd")
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[df["LandCode"].notna()].copy()
    df["IdAgentLand_PK"] = pd.to_numeric(df["IdAgentLand_PK"], errors="coerce")
    df = df.sort_values("IdAgentLand_PK", kind="stable").drop_duplicates(
        "LandCode", keep="last"
    )

    status = df["StatusRental"].astype("string").str.strip()
    df = df.loc[status.isin(STATUS_DIPAKAI)].copy()
    status = status.loc[df.index]

    hasil = pd.DataFrame(
        {
            "No SPBU": df["NomorAgen"].astype("string").str.strip(),
            "Kode Lahan": df["LandCode"].astype("string").str.strip(),
            "Luas (M2)": pd.to_numeric(df["LuasLahan"], errors="coerce"),
            "Harga (Rp)": pd.to_numeric(df["Harga"], errors="coerce"),
            "Tenant": df["NamaTenant"].astype("string").str.strip().fillna("-"),
            "Tanggal Mulai Sewa": df["RentStartDate"].fillna(
                df["TanggalMulaiRentalDate"]
            ),
            "Tanggal Berakhir Sewa": df["RentFinishDate"].fillna(
                df["TanggalBerakhirRentalDate"]
            ),
            "Harga Sewa (Rp)": pd.to_numeric(df["HargaSewa"], errors="coerce"),
            "Status Sewa": status,
            "Status Approval": df["StatusApproval"]
            .astype("string")
            .str.strip()
            .fillna("Tidak Diketahui"),
        }
    )
    return hasil.loc[:, KOLOM_STANDAR]


def gabungkan(
    utama: Path,
    tersewa: Path,
    agentland: Path | None = None,
) -> pd.DataFrame:
    df_utama = pd.read_excel(utama, engine="openpyxl")
    df_nov = pd.read_excel(tersewa, engine="openpyxl")
    for df in (df_utama, df_nov):
        df.columns = [str(c).strip() for c in df.columns]

    # Tanpa AgentLand: perilaku lama (Desember + Tersewa November).
    if agentland is None or not agentland.exists():
        hanya_tersewa = df_nov[
            df_nov["Status Sewa"].astype("string").str.strip().eq("Tersewa")
        ].copy()
        kunci_utama = set(_kunci(df_utama, "Kode Lahan"))
        tambahan = hanya_tersewa.loc[
            ~_kunci(hanya_tersewa, "Kode Lahan").isin(kunci_utama)
        ].copy()
        hasil = pd.concat([df_utama, tambahan], ignore_index=True)
        return hasil.sort_values(
            ["No SPBU", "Kode Lahan"], kind="stable"
        ).reset_index(drop=True)

    # Dengan AgentLand: AgentLand menjadi sumber utama status lahan.
    utama_agent = baca_agentland(agentland)
    kode_agent = set(_kunci(utama_agent, "Kode Lahan"))

    fallback_master = df_utama.loc[
        ~_kunci(df_utama, "Kode Lahan").isin(kode_agent)
    ].copy()
    kode_terpakai = kode_agent | set(_kunci(fallback_master, "Kode Lahan"))

    hanya_tersewa = df_nov[
        df_nov["Status Sewa"].astype("string").str.strip().eq("Tersewa")
    ].copy()
    fallback_nov = hanya_tersewa.loc[
        ~_kunci(hanya_tersewa, "Kode Lahan").isin(kode_terpakai)
    ].copy()

    for df in (fallback_master, fallback_nov):
        for kolom in KOLOM_STANDAR:
            if kolom not in df.columns:
                df[kolom] = pd.NA
        df.drop(columns=[c for c in df.columns if c not in KOLOM_STANDAR], inplace=True)

    hasil = pd.concat(
        [utama_agent, fallback_master[KOLOM_STANDAR], fallback_nov[KOLOM_STANDAR]],
        ignore_index=True,
    )
    return hasil.sort_values(
        ["No SPBU", "Kode Lahan"], kind="stable"
    ).reset_index(drop=True)


def main(
    utama: Path | None = None,
    tersewa: Path = SUMBER_TERSEWA,
    agentland: Path | None = SUMBER_AGENTLAND,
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

    df = gabungkan(utama, tersewa, agentland)
    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output, index=False, sheet_name="NFR Master Lahan", engine="openpyxl")

    status = df["Status Sewa"].astype("string").str.strip()
    tersewa_jumlah = int(status.eq("Tersewa").sum())
    tersedia_jumlah = int(status.eq("Tersedia").sum())
    print(f"Utama        : {utama.name}")
    if agentland is not None and agentland.exists():
        print(f"AgentLand    : {agentland.name} (sumber utama)")
    else:
        print("AgentLand    : tidak ditemukan (fallback Desember + November)")
    print(f"Tersewa      : {tersewa_jumlah:,} baris")
    print(f"Tersedia     : {tersedia_jumlah:,} baris")
    print(f"Total baris  : {len(df):,} | SPBU: {df['No SPBU'].nunique():,}")
    print(f"Output       : {output} ({output.stat().st_size / 1e6:.2f} MB)")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--utama", type=Path, default=None)
    parser.add_argument("--tersewa", type=Path, default=SUMBER_TERSEWA)
    parser.add_argument("--agentland", type=Path, default=SUMBER_AGENTLAND)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    main(
        utama=args.utama,
        tersewa=args.tersewa,
        agentland=args.agentland,
        output=args.output,
    )
