"""Benchmark harga sewa lahan NFR per m² per bulan.

Sumber utama: Master Lahan NFR (`nfr_master_lahan_gabungan.xlsx`) yang sudah
diperkaya Region & Status Level. Harga sewa adalah nilai kontrak (total),
sehingga harga per m² per bulan dihitung dengan membagi durasi kontrak:

    Rp/m²/bulan = Harga Sewa (Rp) ÷ Luas (m²) ÷ Durasi kontrak (bulan)

Atribut Web Kemitraan (harga, Road Type, SES) ditempel berdasarkan `Kode Lahan`
untuk keperluan pembandingan sumber.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from src import analytics as an
from src.data_loader import load_izin_prinsip, load_master_lahan
from src.web_kemitraan import load_web_kemitraan

MIN_SAMPEL_GRUP = 20
HARI_PER_BULAN = 30.4375

KATEGORI_LUAS_BINS = [0, 2, 5, 10, 20, 50, 100, np.inf]
KATEGORI_LUAS_LABELS = [
    "≤2 m²",
    "2–5 m²",
    "5–10 m²",
    "10–20 m²",
    "20–50 m²",
    "50–100 m²",
    ">100 m²",
]

ANOMALI_BINS = [-np.inf, 0.5, 2, 5, np.inf]
ANOMALI_LABELS = [
    "Rendah (<0,5×)",
    "Wajar (0,5–2×)",
    "Tinggi (2–5×)",
    "Ekstrem (≥5×)",
]


def kategori_luas(luas: float) -> str:
    """Kembalikan label kategori luas untuk satu nilai luas (m²)."""
    if luas <= 2:
        return KATEGORI_LUAS_LABELS[0]
    if luas <= 5:
        return KATEGORI_LUAS_LABELS[1]
    if luas <= 10:
        return KATEGORI_LUAS_LABELS[2]
    if luas <= 20:
        return KATEGORI_LUAS_LABELS[3]
    if luas <= 50:
        return KATEGORI_LUAS_LABELS[4]
    if luas <= 100:
        return KATEGORI_LUAS_LABELS[5]
    return KATEGORI_LUAS_LABELS[6]


@st.cache_data(show_spinner="Menyiapkan benchmark harga sewa lahan...")
def load_benchmark_data() -> pd.DataFrame:
    """Muat Master Lahan + atribut Web Kemitraan, hitung Rp/m²/bulan & anomali."""
    izin = load_izin_prinsip()
    lahan = an.prepare_lahan(load_master_lahan(), izin)
    df = lahan.rename(columns={"Kab./Kota": "Kota/Kab"}).copy()

    df["Tanggal Mulai Sewa"] = pd.to_datetime(df["Tanggal Mulai Sewa"], errors="coerce")
    df["Tanggal Berakhir Sewa"] = pd.to_datetime(df["Tanggal Berakhir Sewa"], errors="coerce")
    df["Durasi (bulan)"] = (
        (df["Tanggal Berakhir Sewa"] - df["Tanggal Mulai Sewa"]).dt.days / HARI_PER_BULAN
    )
    df["Harga Sewa (Rp)"] = pd.to_numeric(df["Harga Sewa (Rp)"], errors="coerce").fillna(0.0)
    df["Luas (M2)"] = pd.to_numeric(df["Luas (M2)"], errors="coerce").fillna(0.0)

    valid = df[
        df["Status Sewa"].eq("Tersewa")
        & df["Harga Sewa (Rp)"].gt(0)
        & df["Luas (M2)"].gt(0)
        & df["Durasi (bulan)"].gt(0)
    ].copy()
    valid["Harga per m² per bulan"] = (
        valid["Harga Sewa (Rp)"] / valid["Luas (M2)"] / valid["Durasi (bulan)"]
    )
    valid["Harga per m² per tahun"] = valid["Harga per m² per bulan"] * 12
    valid["Kategori Luas"] = pd.cut(
        valid["Luas (M2)"],
        bins=KATEGORI_LUAS_BINS,
        labels=KATEGORI_LUAS_LABELS,
        include_lowest=True,
    )

    # Tempel atribut Web Kemitraan berdasarkan Kode Lahan (ambil baris berharga tertinggi).
    web = load_web_kemitraan()
    kolom_web = [
        c
        for c in ("Kode Lahan", "Harga Sewa (Rp)", "Road Type", "SES")
        if c in web.columns
    ]
    web_u = (
        web.sort_values("Harga Sewa (Rp)", ascending=False)
        .drop_duplicates("Kode Lahan")[kolom_web]
        .rename(
            columns={
                "Harga Sewa (Rp)": "Harga Web Kemitraan (Rp)",
                "Road Type": "Road Type",
                "SES": "SES",
            }
        )
    )
    valid["Kode Lahan"] = valid["Kode Lahan"].astype("string").str.strip()
    web_u["Kode Lahan"] = web_u["Kode Lahan"].astype("string").str.strip()
    valid = valid.merge(web_u, on="Kode Lahan", how="left")
    valid["Harga Web Kemitraan (Rp)"] = pd.to_numeric(
        valid.get("Harga Web Kemitraan (Rp)"), errors="coerce"
    ).fillna(0.0)
    for col in ("Road Type", "SES"):
        if col not in valid.columns:
            valid[col] = "Tidak diketahui"
        valid[col] = valid[col].fillna("Tidak diketahui").astype("string").str.strip()
        valid[col] = valid[col].mask(valid[col].eq(""), "Tidak diketahui")

    # Benchmark per baris: median Region × Kategori Luas (min. 20 sampel),
    # fallback median Region (min. 20), lalu median nasional.
    nasional = float(valid["Harga per m² per bulan"].median())
    per_region = valid.groupby("Region")["Harga per m² per bulan"]
    reg_med = per_region.transform("median")
    reg_cnt = per_region.transform("count")
    per_grup = valid.groupby(["Region", "Kategori Luas"], observed=True)["Harga per m² per bulan"]
    grp_med = per_grup.transform("median")
    grp_cnt = per_grup.transform("count")

    valid["Benchmark (Rp/m²/bln)"] = np.where(
        grp_cnt >= MIN_SAMPEL_GRUP,
        grp_med,
        np.where(reg_cnt >= MIN_SAMPEL_GRUP, reg_med, nasional),
    )
    valid["Benchmark (Rp/m²/bln)"] = pd.to_numeric(
        valid["Benchmark (Rp/m²/bln)"], errors="coerce"
    ).fillna(nasional)
    valid["Rasio vs Benchmark"] = (
        valid["Harga per m² per bulan"] / valid["Benchmark (Rp/m²/bln)"]
    )
    valid["Gap vs Benchmark (%)"] = (valid["Rasio vs Benchmark"] - 1) * 100
    valid["Kategori Anomali"] = pd.cut(
        valid["Rasio vs Benchmark"],
        bins=ANOMALI_BINS,
        labels=ANOMALI_LABELS,
        right=False,
    )
    valid["Sumber Benchmark"] = np.where(
        grp_cnt >= MIN_SAMPEL_GRUP,
        "Region × Kategori Luas",
        np.where(reg_cnt >= MIN_SAMPEL_GRUP, "Region", "Nasional"),
    )
    return valid.reset_index(drop=True)


def ringkasan_benchmark(df: pd.DataFrame) -> dict:
    per = df["Harga per m² per bulan"]
    return {
        "lahan": int(len(df)),
        "spbu": int(df["No. SPBU"].nunique()),
        "median": float(per.median()) if len(df) else 0.0,
        "mean": float(per.mean()) if len(df) else 0.0,
        "p25": float(per.quantile(0.25)) if len(df) else 0.0,
        "p75": float(per.quantile(0.75)) if len(df) else 0.0,
        "total_sewa": float(df["Harga Sewa (Rp)"].sum()),
        "median_luas": float(df["Luas (M2)"].median()) if len(df) else 0.0,
        "median_durasi": float(df["Durasi (bulan)"].median()) if len(df) else 0.0,
        "ada_di_web": int(df["Harga Web Kemitraan (Rp)"].gt(0).sum()),
        "web_cocok": int(
            (
                df["Harga Web Kemitraan (Rp)"].gt(0)
                & df["Harga Web Kemitraan (Rp)"].eq(df["Harga Sewa (Rp)"])
            ).sum()
        ),
    }


def tabel_benchmark(df: pd.DataFrame, dimensi: str) -> pd.DataFrame:
    """Agregasi benchmark per dimensi (Region/Provinsi/Kota/Kategori Luas/Tipe SPBU)."""
    kolom_harga = "Harga per m² per bulan"
    grouped = (
        df.groupby(dimensi, observed=True)
        .agg(
            **{
                "Jumlah Lahan": (kolom_harga, "size"),
                "Median (Rp/m²/bln)": (kolom_harga, "median"),
                "Rata-rata (Rp/m²/bln)": (kolom_harga, "mean"),
                "P25 (Rp/m²/bln)": (kolom_harga, lambda s: s.quantile(0.25)),
                "P75 (Rp/m²/bln)": (kolom_harga, lambda s: s.quantile(0.75)),
                "Min (Rp/m²/bln)": (kolom_harga, "min"),
                "Max (Rp/m²/bln)": (kolom_harga, "max"),
                "Total Nilai Sewa (Rp)": ("Harga Sewa (Rp)", "sum"),
            }
        )
        .reset_index()
        .sort_values("Jumlah Lahan", ascending=False)
    )
    return grouped


def benchmark_acuan(
    df: pd.DataFrame,
    luas: float,
    region: str | None = None,
) -> tuple[float, int, str]:
    """Benchmark untuk luas & region tertentu dari data hasil filter.

    Mengembalikan (nilai benchmark, jumlah sampel, label sumber).
    """
    if df.empty:
        return 0.0, 0, "-"
    bucket = kategori_luas(luas)
    nasional = float(df["Harga per m² per bulan"].median())
    if region and region != "Nasional":
        sama_region = df[df["Region"].eq(region)]
        if not sama_region.empty:
            grup = sama_region[sama_region["Kategori Luas"].astype(str).eq(bucket)]
            if len(grup) >= MIN_SAMPEL_GRUP:
                return float(grup["Harga per m² per bulan"].median()), len(grup), f"Median {region} × {bucket}"
            if len(sama_region) >= MIN_SAMPEL_GRUP:
                return (
                    float(sama_region["Harga per m² per bulan"].median()),
                    len(sama_region),
                    f"Median {region} (semua luas)",
                )
    grup_nas = df[df["Kategori Luas"].astype(str).eq(bucket)]
    if len(grup_nas) >= MIN_SAMPEL_GRUP:
        return float(grup_nas["Harga per m² per bulan"].median()), len(grup_nas), f"Median nasional × {bucket}"
    return nasional, len(df), "Median nasional (semua luas)"


def kategori_rasio(rasio: float) -> str:
    if rasio < 0.5:
        return ANOMALI_LABELS[0]
    if rasio < 2:
        return ANOMALI_LABELS[1]
    if rasio < 5:
        return ANOMALI_LABELS[2]
    return ANOMALI_LABELS[3]
