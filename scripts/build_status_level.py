"""Bangun peta Status Level SPBU dari file operasional terbaru.

Sumber (prioritas dari atas ke bawah):
  1. Ketersediaan Lahan NFR - <Bulan> <Tahun>.xlsx  -> kolom "Kelas SPBU"
  2. Daftar Progres SPBU Pertamina Way 2.0 - <tanggal>.xlsx
     - sheet "Pasti Pas" -> kolom "KELAS SPBU"
     - sheet "BOA"       -> kolom "KELAS SPBU"

Output:
  Data/status_level.csv  (No. SPBU, Status Level)

Jalankan:
  python scripts/build_status_level.py
  python scripts/build_status_level.py --ketersediaan "F:/Ketersediaan Lahan NFR - Desember 2026.xlsx" --progres "F:/Daftar Progres SPBU Pertamina Way 2.0 - 29 Oktober 2026.xlsx"
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

OUTPUT = ROOT / "Data" / "status_level.csv"

POLA_KETERSEDIAAN = "Ketersediaan Lahan NFR - *.xlsx"
POLA_PROGRES = "Daftar Progres SPBU Pertamina Way 2.0 - *.xlsx"

VALID_LEVEL = ("Pasti Pas Excellent", "Pasti Pas Good", "Basic")

_BULAN = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11,
    "desember": 12,
    # Nama bulan Inggris
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}


def normalize_id(value) -> str | None:
    if pd.isna(value):
        return None
    teks = re.sub(r"\.0$", "", str(value).strip())
    teks = re.sub(r"\s+", "", teks)
    return teks or None


def _tanggal_dari_nama(path: Path) -> tuple[int, int, int]:
    """Urutkan file berdasarkan bulan/tahun (dan tanggal bila ada) pada nama."""
    teks = path.stem.lower()
    bulan = next((no for nama, no in _BULAN.items() if nama in teks), 0)
    tahun = re.search(r"(20\d{2})", teks)
    tanggal = re.search(r"(\d{1,2})\s+(?=[a-z])", teks)
    return (
        int(tahun.group(1)) if tahun else 0,
        bulan,
        int(tanggal.group(1)) if tanggal else 0,
    )


def _cari_terbaru(folder: Path, pola: str) -> Path | None:
    kandidat = list(folder.glob(pola))
    if not kandidat:
        return None
    return max(kandidat, key=_tanggal_dari_nama)


def _rapikan_level(series: pd.Series) -> pd.Series:
    teks = series.astype("string").str.strip()
    teks = teks.replace({"": pd.NA, "-": pd.NA, "#N/A": pd.NA, "0": pd.NA})
    # Samakan penulisan: "PASTI PAS GOOD" -> "Pasti Pas Good".
    teks = teks.str.replace(r"\s+", " ", regex=True).str.title()
    # Hanya tiga level Pertamina Way yang dipakai; nilai lain jadi kosong
    # supaya bisa diisi sumber berikutnya / fallback master.
    return teks.where(teks.isin(VALID_LEVEL))


def baca_ketersediaan(path: Path) -> pd.DataFrame:
    """Ambil No. SPBU + Kelas SPBU dari file mentah Ketersediaan Lahan NFR."""
    df = pd.read_excel(path, header=3, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]
    kolom_level = next(
        (c for c in df.columns if c.lower() in ("kelas spbu", "status level")),
        None,
    )
    if "No SPBU" not in df.columns or kolom_level is None:
        print(f"  ! {path.name}: kolom 'No SPBU'/'Kelas SPBU' tidak ditemukan; dilewati.")
        return pd.DataFrame(columns=["No. SPBU", "Status Level", "Sumber Level"])

    hasil = pd.DataFrame(
        {
            "No. SPBU": df["No SPBU"].map(normalize_id),
            "Status Level": _rapikan_level(df[kolom_level]),
            "Sumber Level": f"Ketersediaan Lahan NFR ({path.stem})",
        }
    )
    return hasil.dropna(subset=["No. SPBU", "Status Level"])


def baca_progres(path: Path) -> pd.DataFrame:
    """Ambil No SPBU + KELAS SPBU dari sheet Pasti Pas dan BOA."""
    bagian: list[pd.DataFrame] = []
    for sheet, header in (("Pasti Pas", 4), ("BOA", 5)):
        try:
            df = pd.read_excel(path, sheet_name=sheet, header=header, engine="openpyxl")
        except ValueError:
            print(f"  ! {path.name}: sheet '{sheet}' tidak ada; dilewati.")
            continue
        df.columns = [str(c).strip() for c in df.columns]
        if "No SPBU" not in df.columns or "KELAS SPBU" not in df.columns:
            print(f"  ! {path.name} [{sheet}]: kolom tidak lengkap; dilewati.")
            continue
        bagian.append(
            pd.DataFrame(
                {
                    "No. SPBU": df["No SPBU"].map(normalize_id),
                    "Status Level": _rapikan_level(df["KELAS SPBU"]),
                    "Sumber Level": f"Daftar Progres Pertamina Way ({sheet})",
                }
            )
        )
    if not bagian:
        return pd.DataFrame(columns=["No. SPBU", "Status Level", "Sumber Level"])
    return pd.concat(bagian, ignore_index=True).dropna(subset=["No. SPBU", "Status Level"])


def build_status_level(
    ketersediaan: Path | None = None,
    progres: Path | None = None,
) -> pd.DataFrame:
    """Gabungkan sumber dengan prioritas Ketersediaan > Pasti Pas > BOA."""
    sumber: list[pd.DataFrame] = []
    if ketersediaan is not None and ketersediaan.exists():
        sumber.append(baca_ketersediaan(ketersediaan))
    if progres is not None and progres.exists():
        sumber.append(baca_progres(progres))
    if not sumber:
        raise SystemExit("Tidak ada file sumber Status Level yang ditemukan.")

    gabungan = pd.concat(sumber, ignore_index=True)
    # drop_duplicates(keep="first") mempertahankan sumber berprioritas tertinggi.
    gabungan = gabungan.drop_duplicates("No. SPBU", keep="first")
    return gabungan.sort_values("No. SPBU").reset_index(drop=True)


def main(
    ketersediaan: Path | None = None,
    progres: Path | None = None,
    output: Path = OUTPUT,
) -> Path:
    ketersediaan = ketersediaan or _cari_terbaru(Path("F:/"), POLA_KETERSEDIAAN)
    progres = progres or _cari_terbaru(Path("F:/"), POLA_PROGRES)

    print(f"Ketersediaan : {ketersediaan.name if ketersediaan else 'tidak ditemukan'}")
    print(f"Progres Way  : {progres.name if progres else 'tidak ditemukan'}")

    df = build_status_level(ketersediaan, progres)

    output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output, index=False, encoding="utf-8-sig")

    print(f"SPBU        : {len(df):,}")
    print("Sebaran     :")
    for level, jumlah in df["Status Level"].value_counts().items():
        print(f"  - {level}: {jumlah:,}")
    print(f"Output      : {output}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ketersediaan", type=Path, default=None)
    parser.add_argument("--progres", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    main(ketersediaan=args.ketersediaan, progres=args.progres, output=args.output)
