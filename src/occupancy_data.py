"""Dataset lahan khusus halaman Occupancy.

Master Lahan Desember 2026 hanya memuat lahan `Tersedia`. Agar Occupancy bisa
dihitung, dataset ini menggabungkan:

  1. `Data/nfr_master_lahan_gabungan.xlsx` — Desember (Tersedia) + Tersewa
     dari snapshot 09-November-2026.
  2. SPBU dengan status **Beroperasi** di `Pengajuan NFR Sewa Lahan` dan
     `Pengajuan NFR Izin Prinsip` 03-December-2026 yang belum punya baris
     `Tersewa` di master.

File Sewa/Izin tidak memuat `Kode Lahan`, sehingga untuk SPBU yang belum
tercatat Tersewa ditambahkan **satu baris aktif per SPBU** sebagai penanda
minimal satu lahan terisi. Baris ini diberi kode `AKTIF-<No SPBU>` dan
`Status Approval = Beroperasi (Sewa/Izin Desember)`.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data_loader import load_izin_prinsip, load_master_lahan, load_sewa_lahan

KODE_AKTIF = "AKTIF-{spbu}"
SUMBER_AKTIF = "Beroperasi (Sewa/Izin Desember)"


def _normalisasi_id(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


@st.cache_data(show_spinner="Menyiapkan data Occupancy...")
def load_occupancy_lahan() -> pd.DataFrame:
    master = load_master_lahan()
    sewa = load_sewa_lahan()
    izin = load_izin_prinsip()

    # SPBU yang sudah punya minimal satu baris Tersewa di master.
    tersewa_ids = set(
        _normalisasi_id(master.loc[master["Status Sewa"].eq("Tersewa"), "No. SPBU"]).dropna()
    )

    # Tenant aktif dari Sewa Lahan (Status Izin Prinsip = Beroperasi).
    sewa_aktif = sewa.loc[
        sewa["Status Izin Prinsip"].astype("string").str.strip().eq("Beroperasi"),
        ["No. SPBU", "Nama Tenant", "Tanggal Mulai Sewa", "Tanggal Berakhir Sewa"],
    ].copy()
    sewa_aktif["No. SPBU"] = _normalisasi_id(sewa_aktif["No. SPBU"])

    # Tenant aktif dari Izin Prinsip (Status = Beroperasi).
    izin_aktif = izin.loc[
        izin["Status"].astype("string").str.strip().eq("Beroperasi"),
        ["No. SPBU", "Nama Tenant", "Tgl Mulai Sewa Lahan", "Tgl Akhir Sewa Lahan"],
    ].rename(
        columns={
            "Tgl Mulai Sewa Lahan": "Tanggal Mulai Sewa",
            "Tgl Akhir Sewa Lahan": "Tanggal Berakhir Sewa",
        }
    )
    izin_aktif["No. SPBU"] = _normalisasi_id(izin_aktif["No. SPBU"])

    aktif = pd.concat([sewa_aktif, izin_aktif], ignore_index=True)
    aktif = aktif.dropna(subset=["No. SPBU"])
    aktif = (
        aktif.groupby("No. SPBU", as_index=False)
        .agg(
            Tenant=("Nama Tenant", "first"),
            **{
                "Tanggal Mulai Sewa": ("Tanggal Mulai Sewa", "min"),
                "Tanggal Berakhir Sewa": ("Tanggal Berakhir Sewa", "max"),
            },
        )
    )

    tambahan_ids = sorted(set(aktif["No. SPBU"]) - tersewa_ids)
    if not tambahan_ids:
        return master

    tambahan = aktif[aktif["No. SPBU"].isin(tambahan_ids)].copy()
    tambahan["Kode Lahan"] = [
        KODE_AKTIF.format(spbu=spbu) for spbu in tambahan["No. SPBU"]
    ]
    tambahan["Luas (M2)"] = 0.0
    tambahan["Harga (Rp)"] = 0.0
    tambahan["Harga Sewa (Rp)"] = 0.0
    tambahan["Status Sewa"] = "Tersewa"
    tambahan["Status Approval"] = SUMBER_AKTIF
    tambahan["Tenant"] = tambahan["Tenant"].fillna("-")

    for kolom in master.columns:
        if kolom not in tambahan.columns:
            tambahan[kolom] = pd.NA

    hasil = pd.concat([master, tambahan[master.columns]], ignore_index=True)
    return hasil.sort_values(["No. SPBU", "Kode Lahan"], kind="stable").reset_index(drop=True)
