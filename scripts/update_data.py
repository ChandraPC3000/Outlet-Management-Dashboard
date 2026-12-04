"""Salin file NFR terbaru ke folder Data/ dan bangun ulang lead time.

Contoh pemakaian (Windows PowerShell):

    python scripts/update_data.py --source "C:\\Users\\acer\\Downloads"
    python scripts/update_data.py --source "C:\\Users\\acer\\Downloads" --push

File yang dicari (tanggal pada nama menentukan versi terbaru):
- Pengajuan NFR Izin Prinsip <tanggal>.xlsx
- NFR Master Lahan <tanggal>.xlsx
- Pengajuan NFR Sewa Lahan <tanggal>.xlsx

Bila ada, file Ketersediaan Lahan NFR - <Bulan> <Tahun>.xlsx juga ikut
disanitasi otomatis (kolom classified dibuang).
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import DATA_DIR, _tanggal_dari_nama  # noqa: E402

POLA = {
    "Pengajuan NFR Izin Prinsip": "Pengajuan NFR Izin Prinsip *.xlsx",
    "NFR Master Lahan": "NFR Master Lahan *.xlsx",
    "Pengajuan NFR Sewa Lahan": "Pengajuan NFR Sewa Lahan *.xlsx",
}


POLA_KETERSEDIAAN = re.compile(
    r"^Ketersediaan Lahan NFR - ([A-Za-z]+) (\d{4})\.xlsx$", re.IGNORECASE
)
_BULAN = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11,
    "desember": 12,
    # Nama bulan Inggris
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7,
    "august": 8, "october": 10, "december": 12,
}


def _pilih_ketersediaan(folder: Path) -> Path | None:
    kandidat = []
    for path in folder.glob("Ketersediaan Lahan NFR - *.xlsx"):
        cocok = POLA_KETERSEDIAAN.match(path.name)
        if not cocok or not path.is_file():
            continue
        bulan = _BULAN.get(cocok.group(1).lower())
        if bulan:
            kandidat.append((int(cocok.group(2)), bulan, path))
    if not kandidat:
        return None
    return max(kandidat, key=lambda item: (item[0], item[1]))[2]


def _cari_file_pic(folder: Path) -> Path | None:
    for lokasi in (folder, Path("F:/")):
        kandidat = [p for p in lokasi.glob("List Lembaga Penyalur *.xlsx") if p.is_file()]
        if kandidat:
            return max(kandidat, key=lambda p: p.stat().st_mtime)
    return None


def _cari_agentland(folder: Path) -> Path | None:
    """Cari AgentLand.xls di folder unduhan atau F:/."""
    for lokasi in (folder, Path("F:/")):
        kandidat = [p for p in lokasi.glob("AgentLand*.xls") if p.is_file()]
        if kandidat:
            return max(kandidat, key=lambda p: p.stat().st_mtime)
    return None


def _pilih_terbaru(folder: Path, awalan: str) -> Path:
    kandidat = [
        p
        for p in folder.glob(f"{awalan} *.xlsx")
        if p.is_file() and _tanggal_dari_nama(p) is not None
    ]
    if not kandidat:
        raise SystemExit(
            f"Tidak menemukan '{awalan} <tanggal>.xlsx' di {folder}. "
            "Unduh file terbaru terlebih dahulu atau ganti --source."
        )
    return max(kandidat, key=lambda p: (_tanggal_dari_nama(p) or date.min, p.name))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path.home() / "Downloads",
        help="Folder tempat file baru diunduh (default: ~/Downloads).",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Commit dan push perubahan Data/ ke origin main setelah update.",
    )
    args = parser.parse_args()

    source = args.source.expanduser().resolve()
    if not source.is_dir():
        raise SystemExit(f"Folder sumber tidak ditemukan: {source}")

    dipilih = {awalan: _pilih_terbaru(source, awalan) for awalan in POLA}
    tanggal = max(_tanggal_dari_nama(p) for p in dipilih.values())
    print(f"Sumber : {source}")
    print(f"Tanggal: {tanggal:%d %B %Y}")

    for awalan, path in dipilih.items():
        for lama in DATA_DIR.glob(POLA[awalan]):
            if lama.name != path.name:
                lama.unlink()
        tujuan = DATA_DIR / path.name
        shutil.copy2(path, tujuan)
        print(f"  + {tujuan.name} ({tujuan.stat().st_size / 1e6:.2f} MB)")

    ketersediaan = _pilih_ketersediaan(source)
    if ketersediaan is not None:
        print(f"  + sanitasi {ketersediaan.name} ...")
        perintah = [
            sys.executable,
            str(ROOT / "scripts" / "build_ketersediaan.py"),
            "--source",
            str(ketersediaan),
            "--output",
            str(DATA_DIR / ketersediaan.name),
        ]
        pic = _cari_file_pic(source)
        if pic is not None:
            perintah += ["--pic", str(pic)]
        subprocess.run(perintah, cwd=ROOT, check=True)
        for lama in DATA_DIR.glob("Ketersediaan Lahan NFR - *.xlsx"):
            if lama.name != ketersediaan.name:
                lama.unlink()
    else:
        print("  - Ketersediaan Lahan terbaru tidak ditemukan; dilewati.")

    print("Membangun ulang Data/status_level.csv (Ketersediaan + Progres Way 2.0) ...")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_status_level.py")],
        cwd=ROOT,
        check=True,
    )

    master_baru = DATA_DIR / dipilih["NFR Master Lahan"].name
    sumber_tersewa = (
        DATA_DIR / "reference" / "NFR Master Lahan 09-November-2026.xlsx"
    )
    if sumber_tersewa.exists():
        print("Menggabungkan Master Lahan terbaru dengan AgentLand + Tersewa November ...")
        perintah = [
            sys.executable,
            str(ROOT / "scripts" / "build_master_lahan_gabungan.py"),
            "--utama",
            str(master_baru),
        ]
        agentland = _cari_agentland(source)
        if agentland is not None:
            perintah += ["--agentland", str(agentland)]
        else:
            print("  - AgentLand.xls tidak ditemukan; memakai Desember + November.")
        subprocess.run(perintah, cwd=ROOT, check=True)
    else:
        print("  - Sumber Tersewa November tidak ada; file gabungan dilewati.")

    print("Membangun ulang Data Lead Time NFR.xlsx ...")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_lead_time.py")],
        cwd=ROOT,
        check=True,
    )

    if not args.push:
        print("\nSelesai. Jalankan dengan --push untuk commit & push otomatis.")
        return

    pesan = f"data: update NFR {tanggal:%d-%B-%Y}"
    subprocess.run(["git", "add", "Data"], cwd=ROOT, check=True)
    commit = subprocess.run(["git", "commit", "-m", pesan], cwd=ROOT)
    if commit.returncode != 0:
        print("Tidak ada perubahan untuk di-commit.")
        return
    subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=True)
    print("Selesai: Data/ sudah di-commit dan di-push ke origin/main.")


if __name__ == "__main__":
    main()
