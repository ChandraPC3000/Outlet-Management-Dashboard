"""Analisis Excel lengkap data lahan Brightspace (`stp_Bright_List_Lahan.xlsx`).

Sumber:
  F:/stp_Bright_List_Lahan.xlsx (sheet `Sheet1`)
  F:/stp_Bright_List_SPBU.xlsx (atribut SPBU/Region; fallback master)
  Data/spbu_master.csv (atribut wilayah & status level)

Output:
  F:/Analisis_Brightspace_List_Lahan_07-December-2026.xlsx

Basis:
  - `Data Lahan`: satu baris per `LandCode` (duplikat diambil record terbaru
    berdasarkan `IdAgentLand_PK`).
  - `Data Mentah`: seluruh baris sumber, dengan penanda duplikat.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import xlsxwriter  # noqa: E402

from build_brightspace_list_analysis import _format_sheet  # noqa: E402
from src.occupancy_export import REGION_LABEL, REGION_ORDER, _region_dari_provinsi  # noqa: E402
from src.spbu_universe import load_spbu_universe  # noqa: E402
from src.wilayah import normalisasi_kota, normalisasi_provinsi  # noqa: E402

SUMBER_LAHAN = Path(r"F:/stp_Bright_List_Lahan.xlsx")
SUMBER_SPBU = Path(r"F:/stp_Bright_List_SPBU.xlsx")
SUMBER_AGENTLAND = Path(r"F:/AgentLand.xls")
SUMBER_SPBU_NFR = Path(r"F:/SPBU_NFR.xlsx")
MASTER = ROOT / "Data" / "spbu_master.csv"
OUTPUT = Path(r"F:/Analisis_Brightspace_List_Lahan_07-December-2026.xlsx")

STATUS_TERSEWA = "Tersewa (NFR aktif)"
STATUS_TERSEDIA = "Tersedia (belum NFR)"

REGION_BY_DIGIT = {
    "1": "Sumbagut",
    "2": "Sumbagsel",
    "3": "JBB",
    "4": "JBT",
    "5": "Jatimbalinus",
    "6": "Kalimantan",
    "7": "Sulawesi",
    "8": "Maluku Papua",
}


def _region_fallback(no_spbu: pd.Series, region: pd.Series) -> pd.Series:
    """Isi Region yang Tidak diketahui dari digit pertama No. SPBU."""
    digit = no_spbu.astype("string").str.strip().str[0].map(REGION_BY_DIGIT)
    return region.where(region.ne("Tidak diketahui"), digit).fillna("Tidak diketahui")


def _muat_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    mentah = pd.read_excel(SUMBER_LAHAN, sheet_name="Sheet1", dtype={"LandCode": str})
    mentah.columns = [str(c).strip() for c in mentah.columns]
    mentah["LandCode"] = mentah["LandCode"].astype("string").str.strip()
    mentah["No. SPBU"] = (
        mentah["LandCode"].astype("string").str.split("-").str[0].str.strip()
    )
    mentah["IdAgentLand_PK"] = pd.to_numeric(
        mentah["IdAgentLand_PK"], errors="coerce"
    )
    for col in ("LandArea", "RentalPrice", "HargaMulai", "lat", "lng"):
        mentah[col] = pd.to_numeric(mentah[col], errors="coerce")

    # Satu baris per LandCode; ambil record terbaru.
    unik = (
        mentah.sort_values("IdAgentLand_PK", kind="stable")
        .drop_duplicates("LandCode", keep="last")
        .copy()
    )

    master = pd.read_csv(MASTER, dtype={"No. SPBU": str}, encoding="utf-8-sig")
    master["No. SPBU"] = master["No. SPBU"].astype(str).str.strip()
    atr = master[
        [
            "No. SPBU",
            "Nama SPBU",
            "Provinsi",
            "Kota/Kabupaten",
            "Status Level",
            "Jenis Lembaga Penyalur",
            "Reguler",
        ]
    ].rename(columns={"Kota/Kabupaten": "Kota/Kabupaten_master"})
    atr = atr.drop_duplicates("No. SPBU")

    for df in (mentah, unik):
        gabung = df.merge(atr, on="No. SPBU", how="left")
        df.drop(columns=[c for c in df.columns if c not in gabung.columns and False], inplace=True)
        # Salin atribut hasil merge.
        for col in (
            "Nama SPBU",
            "Provinsi",
            "Kota/Kabupaten_master",
            "Status Level",
            "Jenis Lembaga Penyalur",
            "Reguler",
        ):
            df[col] = gabung[col].values

    for df in (mentah, unik):
        df["Provinsi"] = df["Provinsi"].map(normalisasi_provinsi)
        df["Kota/Kab"] = df["Kota/Kabupaten_master"].map(normalisasi_kota)
        df["Region"] = (
            df["Provinsi"].map(_region_dari_provinsi).fillna("Tidak diketahui")
        )
        df["Region"] = _region_fallback(df["No. SPBU"], df["Region"])
        df["Status NFR"] = df["RentStatName"].map(
            {"Tersewa": STATUS_TERSEWA, "Tersedia": STATUS_TERSEDIA}
        ).fillna(df["RentStatName"])
        df["Posisi Lahan"] = df["LandPosition"].map(
            {"IN": "Dalam SPBU (IN)", "OU": "Luar SPBU (OU)"}
        ).fillna(df["LandPosition"].fillna("Tidak diketahui"))
        df["Periode Sewa"] = df["RentalPeriodName"].map(
            {"Tahun": "Per Tahun", "Bulan": "Per Bulan"}
        ).fillna(df["RentalPeriodName"].fillna("Tidak diketahui"))
        df["Luas (m2)"] = df["LandArea"].fillna(0.0)
        df["Harga Sewa (Rp)"] = df["RentalPrice"].fillna(0.0)

    mentah["Duplikat LandCode"] = np.where(
        mentah.duplicated("LandCode", keep=False), "Ya", "Tidak"
    )
    return mentah, unik, master


def _ringkas_dimensi(
    df: pd.DataFrame, dimensi: list[str]
) -> pd.DataFrame:
    grouped = (
        df.groupby(dimensi, dropna=False)
        .agg(
            **{
                "SPBU": ("No. SPBU", "nunique"),
                "Lahan": ("LandCode", "nunique"),
                "Lahan Tersewa": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersewa").sum()),
                ),
                "Lahan Tersedia": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersedia").sum()),
                ),
                "Luas Total (m2)": ("Luas (m2)", "sum"),
                "Luas Tersewa (m2)": (
                    "Luas (m2)",
                    lambda s: float(s[df.loc[s.index, "RentStatName"].eq("Tersewa")].sum()),
                ),
                "Luas Tersedia (m2)": (
                    "Luas (m2)",
                    lambda s: float(s[df.loc[s.index, "RentStatName"].eq("Tersedia")].sum()),
                ),
                "Median Luas (m2)": ("Luas (m2)", "median"),
            }
        )
        .reset_index()
    )
    memiliki = (
        df.loc[df["RentStatName"].eq("Tersewa")]
        .groupby(dimensi)["No. SPBU"]
        .nunique()
        .rename("SPBU Memiliki NFR")
    )
    grouped = grouped.merge(
        memiliki, left_on=dimensi, right_index=True, how="left"
    )
    grouped["SPBU Memiliki NFR"] = (
        grouped["SPBU Memiliki NFR"].fillna(0).astype(int)
    )
    grouped["SPBU Belum Memiliki NFR"] = (
        grouped["SPBU"] - grouped["SPBU Memiliki NFR"]
    )
    grouped["% Lahan Tersewa"] = (
        grouped["Lahan Tersewa"] / grouped["Lahan"].replace(0, np.nan)
    )
    grouped["% Luas Tersewa"] = (
        grouped["Luas Tersewa (m2)"]
        / grouped["Luas Total (m2)"].replace(0, np.nan)
    )
    grouped["% SPBU Memiliki NFR"] = (
        grouped["SPBU Memiliki NFR"] / grouped["SPBU"].replace(0, np.nan)
    )
    return grouped


def _total_dimensi(
    tabel: pd.DataFrame,
    df: pd.DataFrame,
    label_col: str,
    total_universe: int | None = None,
) -> pd.DataFrame:
    total = {col: np.nan for col in tabel.columns}
    total[label_col] = "Grand Total"
    total["SPBU"] = int(df["No. SPBU"].nunique())
    total["Lahan"] = int(df["LandCode"].nunique())
    total["Lahan Tersewa"] = int(df["RentStatName"].eq("Tersewa").sum())
    total["Lahan Tersedia"] = int(df["RentStatName"].eq("Tersedia").sum())
    total["Luas Total (m2)"] = float(df["Luas (m2)"].sum())
    total["Luas Tersewa (m2)"] = float(
        df.loc[df["RentStatName"].eq("Tersewa"), "Luas (m2)"].sum()
    )
    total["Luas Tersedia (m2)"] = float(
        df.loc[df["RentStatName"].eq("Tersedia"), "Luas (m2)"].sum()
    )
    total["Median Luas (m2)"] = float(df["Luas (m2)"].median())
    total["SPBU Memiliki NFR"] = int(
        df.loc[df["RentStatName"].eq("Tersewa"), "No. SPBU"].nunique()
    )
    total["SPBU Belum Memiliki NFR"] = total["SPBU"] - total["SPBU Memiliki NFR"]
    total["% Lahan Tersewa"] = (
        total["Lahan Tersewa"] / total["Lahan"] if total["Lahan"] else 0
    )
    total["% Luas Tersewa"] = (
        total["Luas Tersewa (m2)"] / total["Luas Total (m2)"]
        if total["Luas Total (m2)"]
        else 0
    )
    total["% SPBU Memiliki NFR"] = (
        total["SPBU Memiliki NFR"] / total["SPBU"] if total["SPBU"] else 0
    )
    if total_universe is not None and "Total SPBU" in tabel.columns:
        total["Total SPBU"] = int(total_universe)
        total["SPBU Tanpa Data Lahan"] = int(total_universe - total["SPBU"])
        total["% SPBU Punya Data Lahan"] = (
            total["SPBU"] / total_universe if total_universe else 0
        )
        total["SPBU Belum NFR (Punya Lahan)"] = (
            total["SPBU"] - total["SPBU Memiliki NFR"]
        )
        total["SPBU Belum Memiliki NFR"] = (
            total_universe - total["SPBU Memiliki NFR"]
        )
        total["% SPBU Memiliki NFR"] = (
            total["SPBU Memiliki NFR"] / total_universe if total_universe else 0
        )
    return pd.concat([tabel, pd.DataFrame([total])], ignore_index=True)


def _total_harga(tabel: pd.DataFrame, df: pd.DataFrame, label_col: str) -> pd.DataFrame:
    total = {col: np.nan for col in tabel.columns}
    total[label_col] = "Grand Total"
    total["Jumlah Lahan"] = int(len(df))
    total["Harga Terendah"] = float(df["Harga Sewa (Rp)"].min())
    total["Median Harga"] = float(df["Harga Sewa (Rp)"].median())
    total["Rata-rata Harga"] = float(df["Harga Sewa (Rp)"].mean())
    total["Harga Tertinggi"] = float(df["Harga Sewa (Rp)"].max())
    return pd.concat([tabel, pd.DataFrame([total])], ignore_index=True)


def _ringkas_latlot(df: pd.DataFrame, dims: list[str]) -> pd.DataFrame:
    g = (
        df.groupby(dims, dropna=False)
        .agg(
            **{
                "Total SPBU NFR": ("AgentNo", "size"),
                "Lat/Lot Valid": ("Valid Lat/Lot", "sum"),
                "Sudah di Brightspace": ("Di Brightspace", "sum"),
            }
        )
        .reset_index()
    )
    g["Tanpa Lat/Lot"] = g["Total SPBU NFR"] - g["Lat/Lot Valid"]
    g["Belum di Brightspace"] = g["Total SPBU NFR"] - g["Sudah di Brightspace"]
    g["% Tanpa Lat/Lot"] = g["Tanpa Lat/Lot"] / g["Total SPBU NFR"].replace(0, np.nan)
    g["% Belum di Brightspace"] = (
        g["Belum di Brightspace"] / g["Total SPBU NFR"].replace(0, np.nan)
    )
    return g


def _total_latlot(tabel: pd.DataFrame, df: pd.DataFrame, label_col: str) -> pd.DataFrame:
    total = {col: np.nan for col in tabel.columns}
    total[label_col] = "Grand Total"
    total["Total SPBU NFR"] = int(len(df))
    total["Lat/Lot Valid"] = int(df["Valid Lat/Lot"].sum())
    total["Sudah di Brightspace"] = int(df["Di Brightspace"].sum())
    total["Tanpa Lat/Lot"] = total["Total SPBU NFR"] - total["Lat/Lot Valid"]
    total["Belum di Brightspace"] = (
        total["Total SPBU NFR"] - total["Sudah di Brightspace"]
    )
    total["% Tanpa Lat/Lot"] = total["Tanpa Lat/Lot"] / total["Total SPBU NFR"]
    total["% Belum di Brightspace"] = (
        total["Belum di Brightspace"] / total["Total SPBU NFR"]
    )
    return pd.concat([tabel, pd.DataFrame([total])], ignore_index=True)


def build(sumber_lahan: Path = SUMBER_LAHAN, output: Path = OUTPUT) -> Path:
    mentah, df, _ = _muat_data()

    total_spbu = int(df["No. SPBU"].nunique())
    total_lahan = int(df["LandCode"].nunique())
    total_mentah = int(len(mentah))
    duplikat_baris = int(len(mentah) - total_lahan)
    duplikat_kode = int(
        mentah.loc[mentah["Duplikat LandCode"].eq("Ya"), "LandCode"].nunique()
    )
    tersewa = int(df["RentStatName"].eq("Tersewa").sum())
    tersedia = int(df["RentStatName"].eq("Tersedia").sum())
    luas_total = float(df["Luas (m2)"].sum())
    luas_tersewa = float(
        df.loc[df["RentStatName"].eq("Tersewa"), "Luas (m2)"].sum()
    )
    luas_tersedia = float(
        df.loc[df["RentStatName"].eq("Tersedia"), "Luas (m2)"].sum()
    )
    spbu_nfr = int(df.loc[df["RentStatName"].eq("Tersewa"), "No. SPBU"].nunique())

    # Kelengkapan data lahan terhadap universe SPBU operasional.
    universe = load_spbu_universe().copy()
    universe["No. SPBU"] = universe["No. SPBU"].astype(str).str.strip()
    region_label = universe["Region"].map(REGION_LABEL).fillna(universe["Region"])
    universe["Region"] = _region_fallback(universe["No. SPBU"], region_label)
    land_ids = set(df["No. SPBU"].dropna().astype(str))
    universe_ids = set(universe["No. SPBU"].dropna().astype(str))
    df_region = df[df["No. SPBU"].astype(str).isin(universe_ids)].copy()

    total_spbu_all = total_spbu
    total_spbu = int(df_region["No. SPBU"].nunique())
    spbu_nfr = int(
        df_region.loc[
            df_region["RentStatName"].eq("Tersewa"), "No. SPBU"
        ].nunique()
    )
    spbu_belum_lahan = total_spbu - spbu_nfr
    universe["Punya Data Lahan"] = universe["No. SPBU"].isin(land_ids)
    tanpa_lahan = universe.loc[~universe["Punya Data Lahan"]].copy()
    total_universe = int(universe["No. SPBU"].nunique())
    belum_nfr_total = total_universe - spbu_nfr
    punya_lahan = int(universe["Punya Data Lahan"].sum())
    belum_lahan = total_universe - punya_lahan
    reguler_belum_lahan = int(tanpa_lahan["Reguler"].astype(bool).sum())

    # Cek khusus untuk laporan: bandingkan file analisis vs AgentLand.
    stp_harga = pd.to_numeric(mentah["Harga Sewa (Rp)"], errors="coerce")
    stp_harga_unik = pd.to_numeric(df["Harga Sewa (Rp)"], errors="coerce")
    stp_landcode_kosong = int(mentah["LandCode"].isna().sum())
    stp_harga_rows = int(((stp_harga > 0) & (stp_harga < 1000)).sum())
    stp_harga_unik_count = int(
        ((stp_harga_unik > 0) & (stp_harga_unik < 1000)).sum()
    )

    agent_landcode_kosong = 0
    agent_harga_rows = 0
    agent_harga_unik_count = 0
    agent_tidak_aktif_rows = 0
    agent_tidak_aktif_unik_count = 0
    agent_status1_rows = 0
    agent_status1_unik = 0
    agent_status3_rows = 0
    agent_status3_unik = 0
    agent_status4_rows = 0
    agent_status4_unik = 0
    if SUMBER_AGENTLAND.exists():
        agent = pd.read_excel(SUMBER_AGENTLAND, engine="xlrd")
        agent["IdAgentLand_PK"] = pd.to_numeric(
            agent["IdAgentLand_PK"], errors="coerce"
        )
        agent["LandCodeStr"] = agent["LandCode"].astype("string").str.strip()
        agent_unik = (
            agent.loc[agent["LandCode"].notna()]
            .sort_values("IdAgentLand_PK", kind="stable")
            .drop_duplicates("LandCode", keep="last")
        )
        agent_harga = pd.to_numeric(agent["Harga"], errors="coerce")
        agent_harga_u = pd.to_numeric(agent_unik["Harga"], errors="coerce")
        agent_approval = pd.to_numeric(agent["StatusApprovalId"], errors="coerce")
        agent_approval_u = pd.to_numeric(
            agent_unik["StatusApprovalId"], errors="coerce"
        )
        agent_landcode_kosong = int(agent["LandCode"].isna().sum())
        agent_harga_rows = int(
            ((agent_harga > 0) & (agent_harga < 1000)).sum()
        )
        agent_harga_unik_count = int(
            ((agent_harga_u > 0) & (agent_harga_u < 1000)).sum()
        )
        agent_tidak_aktif_rows = int((agent_approval != 2).sum())
        agent_tidak_aktif_unik_count = int((agent_approval_u != 2).sum())
        agent_status1_rows = int((agent_approval == 1).sum())
        agent_status1_unik = int((agent_approval_u == 1).sum())
        agent_status3_rows = int((agent_approval == 3).sum())
        agent_status3_unik = int((agent_approval_u == 3).sum())
        agent_status4_rows = int((agent_approval == 4).sum())
        agent_status4_unik = int((agent_approval_u == 4).sum())

    # Data SPBU NFR + lat/lot (poin analisis 4).
    df_spbu_nfr = pd.read_excel(SUMBER_SPBU_NFR, dtype={"AgentNo": str})
    df_spbu_nfr["AgentNo"] = df_spbu_nfr["AgentNo"].astype(str).str.strip()
    df_spbu_nfr["Region"] = (
        df_spbu_nfr["RegionName"].map(REGION_LABEL).fillna(df_spbu_nfr["RegionName"])
    )
    df_spbu_nfr["Provinsi"] = df_spbu_nfr["ProvinceName"].map(normalisasi_provinsi)
    df_spbu_nfr["Kota/Kab"] = df_spbu_nfr["RegencyName"].map(normalisasi_kota)
    lat_nfr = pd.to_numeric(df_spbu_nfr["lat"], errors="coerce")
    lng_nfr = pd.to_numeric(df_spbu_nfr["lng"], errors="coerce")
    df_spbu_nfr["Valid Lat/Lot"] = ~(
        lat_nfr.isna()
        | lng_nfr.isna()
        | lat_nfr.eq(0)
        | lng_nfr.eq(0)
        | lat_nfr.lt(-12)
        | lat_nfr.gt(7)
        | lng_nfr.lt(94)
        | lng_nfr.gt(142)
    )
    df_spbu_nfr["Di Brightspace"] = df_spbu_nfr["AgentNo"].isin(land_ids)
    total_spbu_nfr = int(len(df_spbu_nfr))
    valid_latlot = int(df_spbu_nfr["Valid Lat/Lot"].sum())
    tanpa_latlot = total_spbu_nfr - valid_latlot
    nfr_di_bright = int(df_spbu_nfr["Di Brightspace"].sum())
    nfr_belum_bright = total_spbu_nfr - nfr_di_bright

    region = _ringkas_dimensi(df_region, ["Region"])
    universe_region = (
        universe.groupby("Region", dropna=False)["No. SPBU"]
        .nunique()
        .rename("Total SPBU")
    )
    region = region.merge(
        universe_region, left_on="Region", right_index=True, how="outer"
    )
    region["SPBU"] = region["SPBU"].fillna(0).astype(int)
    region["Total SPBU"] = region["Total SPBU"].fillna(0).astype(int)
    region["SPBU Tanpa Data Lahan"] = region["Total SPBU"] - region["SPBU"]
    region["% SPBU Punya Data Lahan"] = (
        region["SPBU"] / region["Total SPBU"].replace(0, np.nan)
    )
    region = region.rename(
        columns={"SPBU Belum Memiliki NFR": "SPBU Belum NFR (Punya Lahan)"}
    )
    region["SPBU Belum Memiliki NFR"] = (
        region["Total SPBU"] - region["SPBU Memiliki NFR"]
    )
    region["% SPBU Memiliki NFR"] = (
        region["SPBU Memiliki NFR"] / region["Total SPBU"].replace(0, np.nan)
    )
    for col in (
        "Lahan",
        "Lahan Tersewa",
        "Lahan Tersedia",
        "Luas Total (m2)",
        "Luas Tersewa (m2)",
        "Luas Tersedia (m2)",
        "SPBU Memiliki NFR",
        "SPBU Belum NFR (Punya Lahan)",
        "SPBU Belum Memiliki NFR",
    ):
        region[col] = region[col].fillna(0)
    region = region[
        [
            "Region",
            "SPBU Memiliki NFR",
            "SPBU Belum Memiliki NFR",
            "SPBU",
            "SPBU Tanpa Data Lahan",
            "Total SPBU",
            "% SPBU Punya Data Lahan",
            "% SPBU Memiliki NFR",
            "Lahan Tersewa",
            "Lahan Tersedia",
            "Lahan",
            "% Lahan Tersewa",
            "SPBU Belum NFR (Punya Lahan)",
            "Luas Total (m2)",
            "Luas Tersewa (m2)",
            "Luas Tersedia (m2)",
            "Median Luas (m2)",
            "% Luas Tersewa",
        ]
    ]
    region["_u"] = region["Region"].map({r: i for i, r in enumerate(REGION_ORDER)})
    region = region.sort_values(["_u", "SPBU"], ascending=[True, False]).drop(columns="_u")
    region = _total_dimensi(region, df_region, "Region", total_universe=total_universe)

    sheet1 = region[
        [
            "Region",
            "SPBU Memiliki NFR",
            "SPBU Belum Memiliki NFR",
            "SPBU",
            "SPBU Tanpa Data Lahan",
            "Total SPBU",
            "% SPBU Punya Data Lahan",
            "% SPBU Memiliki NFR",
            "Lahan Tersewa",
            "Lahan Tersedia",
            "Lahan",
            "% Lahan Tersewa",
        ]
    ].copy()

    provinsi = _ringkas_dimensi(df, ["Region", "Provinsi"])
    provinsi["_u"] = provinsi["Region"].map({r: i for i, r in enumerate(REGION_ORDER)})
    provinsi = provinsi.sort_values(["_u", "SPBU"], ascending=[True, False]).drop(columns="_u")
    provinsi = _total_dimensi(provinsi, df, "Region")

    kota = _ringkas_dimensi(df, ["Region", "Provinsi", "Kota/Kab"])
    kota["_u"] = kota["Region"].map({r: i for i, r in enumerate(REGION_ORDER)})
    kota = kota.sort_values(["_u", "SPBU"], ascending=[True, False]).drop(columns="_u")
    kota = _total_dimensi(kota, df, "Region")

    latlot_region = _ringkas_latlot(df_spbu_nfr, ["Region"])
    latlot_region["_u"] = latlot_region["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    latlot_region = latlot_region.sort_values(
        ["_u", "Total SPBU NFR"], ascending=[True, False]
    ).drop(columns="_u")
    latlot_region = _total_latlot(latlot_region, df_spbu_nfr, "Region")

    latlot_prov = _ringkas_latlot(df_spbu_nfr, ["Region", "Provinsi"])
    latlot_prov["_u"] = latlot_prov["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    latlot_prov = latlot_prov.sort_values(
        ["_u", "Total SPBU NFR"], ascending=[True, False]
    ).drop(columns="_u")
    latlot_prov = _total_latlot(latlot_prov, df_spbu_nfr, "Region")

    latlot_kab = _ringkas_latlot(df_spbu_nfr, ["Region", "Provinsi", "Kota/Kab"])
    latlot_kab["_u"] = latlot_kab["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    latlot_kab = latlot_kab.sort_values(
        ["_u", "Total SPBU NFR"], ascending=[True, False]
    ).drop(columns="_u")
    latlot_kab = _total_latlot(latlot_kab, df_spbu_nfr, "Region")

    level = _ringkas_dimensi(df, ["Status Level"])
    level = level.sort_values("Lahan", ascending=False)
    level = _total_dimensi(level, df, "Status Level")

    posisi = _ringkas_dimensi(df, ["Posisi Lahan"])
    posisi = posisi.sort_values("Lahan", ascending=False)
    posisi = _total_dimensi(posisi, df, "Posisi Lahan")

    periode = _ringkas_dimensi(df, ["Periode Sewa"])
    periode = periode.sort_values("Lahan", ascending=False)
    periode = _total_dimensi(periode, df, "Periode Sewa")

    harga_region = (
        df.groupby("Region", dropna=False)
        .agg(
            **{
                "Jumlah Lahan": ("LandCode", "size"),
                "Harga Terendah": ("Harga Sewa (Rp)", "min"),
                "Median Harga": ("Harga Sewa (Rp)", "median"),
                "Rata-rata Harga": ("Harga Sewa (Rp)", "mean"),
                "Harga Tertinggi": ("Harga Sewa (Rp)", "max"),
            }
        )
        .reset_index()
    )
    harga_region["_u"] = harga_region["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    harga_region = harga_region.sort_values(["_u", "Region"]).drop(columns="_u")
    harga_region = _total_harga(harga_region, df, "Region")

    harga_status = (
        df.groupby("Status NFR", dropna=False)
        .agg(
            **{
                "Jumlah Lahan": ("LandCode", "size"),
                "Harga Terendah": ("Harga Sewa (Rp)", "min"),
                "Median Harga": ("Harga Sewa (Rp)", "median"),
                "Rata-rata Harga": ("Harga Sewa (Rp)", "mean"),
                "Harga Tertinggi": ("Harga Sewa (Rp)", "max"),
            }
        )
        .reset_index()
    )
    harga_status = _total_harga(harga_status, df, "Status NFR")

    spbu = (
        df.groupby("No. SPBU", dropna=False)
        .agg(
            **{
                "Nama SPBU": ("Nama SPBU", "first"),
                "Region": ("Region", "first"),
                "Provinsi": ("Provinsi", "first"),
                "Kota/Kab": ("Kota/Kab", "first"),
                "Status Level": ("Status Level", "first"),
                "Jenis Lembaga Penyalur": ("Jenis Lembaga Penyalur", "first"),
                "Reguler": ("Reguler", "first"),
                "Jumlah Lahan": ("LandCode", "size"),
                "Lahan Tersewa": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersewa").sum()),
                ),
                "Lahan Tersedia": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersedia").sum()),
                ),
                "Luas Total (m2)": ("Luas (m2)", "sum"),
                "Luas Tersewa (m2)": (
                    "Luas (m2)",
                    lambda s: float(s[df.loc[s.index, "RentStatName"].eq("Tersewa")].sum()),
                ),
                "Harga Median (Rp)": ("Harga Sewa (Rp)", "median"),
            }
        )
        .reset_index()
    )
    spbu["Status NFR"] = np.where(
        spbu["Lahan Tersewa"] > 0, "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"
    )
    spbu["Occupancy Lahan (%)"] = (
        spbu["Lahan Tersewa"] / spbu["Jumlah Lahan"].replace(0, np.nan)
    )
    spbu["Occupancy Luas (%)"] = (
        spbu["Luas Tersewa (m2)"] / spbu["Luas Total (m2)"].replace(0, np.nan)
    )
    spbu["Reguler"] = spbu["Reguler"].fillna(False).map({True: "Ya", False: "Tidak"})
    spbu = spbu.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No. SPBU"], kind="stable"
    )

    tanpa_lahan_out = tanpa_lahan[
        [
            "No. SPBU",
            "Nama SPBU",
            "Region",
            "Provinsi",
            "Kota/Kabupaten",
            "Status Level",
            "Tipe SPBU",
            "Reguler",
            "Sumber",
        ]
    ].copy()
    tanpa_lahan_out["Region"] = (
        tanpa_lahan_out["Region"].map(REGION_LABEL).fillna(tanpa_lahan_out["Region"])
    )
    tanpa_lahan_out["Reguler"] = (
        tanpa_lahan_out["Reguler"].fillna(False).map({True: "Ya", False: "Tidak"})
    )
    tanpa_lahan_out = tanpa_lahan_out.rename(
        columns={
            "No. SPBU": "No SPBU",
            "Kota/Kabupaten": "Kota/Kab",
            "Tipe SPBU": "Tipe SPBU",
        }
    )
    tanpa_lahan_out = tanpa_lahan_out.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No SPBU"], kind="stable"
    )

    top_region = region[region["Region"].ne("Grand Total")].sort_values(
        "Lahan", ascending=False
    ).iloc[0]
    top_prov = provinsi[provinsi["Provinsi"].notna()].sort_values(
        "Lahan", ascending=False
    ).iloc[0]
    top_kota = kota[kota["Kota/Kab"].notna()].sort_values(
        "Lahan", ascending=False
    ).iloc[0]
    top_level = level[level["Status Level"].ne("Grand Total")].sort_values(
        "Lahan", ascending=False
    ).iloc[0]
    top_posisi = posisi[posisi["Posisi Lahan"].ne("Grand Total")].sort_values(
        "Lahan", ascending=False
    ).iloc[0]

    ringkasan = pd.DataFrame(
        [
            ("Jumlah SPBU unik", total_spbu, "Di universe; 1 SPBU di luar universe tidak dihitung"),
            ("SPBU di luar universe", total_spbu_all - total_spbu, "Prefix `LandCode` tidak ada di universe"),
            ("Jumlah lahan unik", total_lahan, "Satu `LandCode` setelah deduplikasi"),
            ("Total baris mentah", total_mentah, "Sebelum deduplikasi"),
            ("Baris duplikat LandCode", duplikat_baris, f"{duplikat_kode:,} kode punya >1 baris".replace(",", ".")),
            ("Lahan Tersewa", tersewa, STATUS_TERSEWA),
            ("Lahan Tersedia", tersedia, STATUS_TERSEDIA),
            ("% Lahan Tersewa", tersewa / total_lahan if total_lahan else 0, "Basis jumlah lahan"),
            ("Luas total (m2)", luas_total, "Termasuk outlier luas"),
            ("Median luas (m2)", float(df["Luas (m2)"].median()), "Lebih tahan outlier"),
            ("Luas Tersewa (m2)", luas_tersewa, ""),
            ("Luas Tersedia (m2)", luas_tersedia, ""),
            ("% Luas Tersewa", luas_tersewa / luas_total if luas_total else 0, "Basis luas; hati-hati outlier"),
            ("SPBU Memiliki NFR", spbu_nfr, "Punya minimal 1 lahan Tersewa"),
            ("SPBU Belum Memiliki NFR", belum_nfr_total, "Total SPBU - SPBU Memiliki NFR"),
            ("SPBU Belum NFR (Punya Lahan)", spbu_belum_lahan, "Punya data lahan, tapi tidak ada yang Tersewa"),
            ("% SPBU Memiliki NFR", spbu_nfr / total_universe if total_universe else 0, "SPBU memiliki NFR ÷ total universe"),
            ("SPBU di universe", total_universe, "Reguler + existing operasional"),
            ("SPBU punya data lahan", punya_lahan, "Muncul di file lahan Brightspace"),
            ("SPBU belum isi data lahan", belum_lahan, "Tidak muncul di file lahan"),
            ("% SPBU sudah isi data lahan", punya_lahan / total_universe if total_universe else 0, "Punya data lahan ÷ universe"),
            ("SPBU Reguler belum isi data lahan", reguler_belum_lahan, "Dari total SPBU Reguler di universe"),
            ("Jumlah Region", int(df.loc[df["Region"].ne("Tidak diketahui"), "Region"].nunique()), "8 region operasional + Tidak diketahui"),
            ("Jumlah Provinsi", int(df.loc[df["Provinsi"].ne("Tidak diketahui"), "Provinsi"].nunique()), ""),
            ("Jumlah Kab/Kota", int(df.loc[df["Kota/Kab"].ne("Tidak diketahui"), "Kota/Kab"].nunique()), ""),
            ("Jumlah Status Level", int(df["Status Level"].nunique()), ""),
            ("Harga Terendah (Rp)", float(df["Harga Sewa (Rp)"].min()), "Seluruh lahan unik"),
            ("Median Harga (Rp)", float(df["Harga Sewa (Rp)"].median()), ""),
            ("Harga Tertinggi (Rp)", float(df["Harga Sewa (Rp)"].max()), "Ada outlier"),
            ("Region dengan lahan terbanyak", f"{top_region['Region']} ({int(top_region['Lahan']):,})".replace(",", "."), ""),
            ("Provinsi dengan lahan terbanyak", f"{top_prov['Provinsi']} ({int(top_prov['Lahan']):,})".replace(",", "."), ""),
            ("Kab/Kota dengan lahan terbanyak", f"{top_kota['Kota/Kab']} ({int(top_kota['Lahan']):,})".replace(",", "."), ""),
            ("Status Level dengan lahan terbanyak", f"{top_level['Status Level']} ({int(top_level['Lahan']):,})".replace(",", "."), ""),
            ("Posisi lahan terbanyak", f"{top_posisi['Posisi Lahan']} ({int(top_posisi['Lahan']):,})".replace(",", "."), ""),
            ("Lahan > 100.000 m2", int((df["Luas (m2)"] > 100000).sum()), "Perlu dicek sebagai outlier"),
        ],
        columns=["Metrik", "Nilai", "Keterangan"],
    )

    cek_data = pd.DataFrame(
        [
            ("1a", "Kode lahan kosong", "stp_Bright_List_Lahan.xlsx", stp_landcode_kosong, 0, None, "Semua baris punya LandCode."),
            ("1b", "Kode lahan kosong", "AgentLand.xls", agent_landcode_kosong, 0, None, "Baris dengan LandCode null; tidak ada kode lahan."),
            ("2a", "Harga sewa > 0 dan < Rp1.000", "stp_Bright_List_Lahan.xlsx (RentalPrice)", stp_harga_rows, stp_harga_unik_count, None, "Harga 0 dikecualikan karena tidak tampil di Brightspace."),
            ("2b", "Harga sewa > 0 dan < Rp1.000", "AgentLand.xls (Harga)", agent_harga_rows, agent_harga_unik_count, None, "Harga 0 dikecualikan."),
            ("3", "Lahan tidak aktif (StatusApprovalId ≠ 2)", "AgentLand.xls", agent_tidak_aktif_rows, agent_tidak_aktif_unik_count, None, "StatusApprovalId selain 2 = tidak aktif."),
            ("3a", "- StatusApprovalId = 1", "AgentLand.xls", agent_status1_rows, agent_status1_unik, None, "Tidak aktif."),
            ("3b", "- StatusApprovalId = 3", "AgentLand.xls", agent_status3_rows, agent_status3_unik, None, "Tidak aktif."),
            ("3c", "- StatusApprovalId = 4", "AgentLand.xls", agent_status4_rows, agent_status4_unik, None, "Tidak aktif."),
            ("4", "Total SPBU di SPBU_NFR.xlsx", "SPBU_NFR.xlsx", None, None, total_spbu_nfr, "Total mengikuti file SPBU_NFR."),
            ("4a", "SPBU punya lat/lot valid", "SPBU_NFR.xlsx", None, None, valid_latlot, "Latitude/longitude dalam rentang Indonesia dan bukan 0."),
            ("4b", "SPBU tanpa lat/lot valid", "SPBU_NFR.xlsx", None, None, tanpa_latlot, "Lat/lot kosong, 0, atau di luar rentang."),
            ("4c", "SPBU sudah ada di Brightspace", "SPBU_NFR.xlsx vs stp_Bright_List_Lahan", None, None, nfr_di_bright, "AgentNo ada di data lahan Brightspace."),
            ("4d", "SPBU belum ada di Brightspace", "SPBU_NFR.xlsx vs stp_Bright_List_Lahan", None, None, nfr_belum_bright, "AgentNo tidak ada di data lahan Brightspace."),
        ],
        columns=["No", "Pemeriksaan", "Basis Data", "Jumlah Baris", "Lahan Unik", "Jumlah SPBU", "Catatan"],
    )

    data_lahan = df[
        [
            "No. SPBU",            "LandCode",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "Nama SPBU",
            "Status Level",
            "Jenis Lembaga Penyalur",
            "Reguler",
            "RentStatName",
            "Status NFR",
            "Luas (m2)",
            "Harga Sewa (Rp)",
            "Posisi Lahan",
            "Periode Sewa",
            "FloorPosition",
            "LandName",
            "LandDescription",
            "lat",
            "lng",
            "Address",
            "IdAgentLand_PK",
            "IdAgent_FK",
            "NearMe",
        ]
    ].rename(
        columns={
            "LandCode": "Kode Lahan",
            "Reguler": "SPBU Reguler",
            "RentStatName": "Status Sewa",
            "lat": "Latitude",
            "lng": "Longitude",
            "Address": "Alamat",
            "FloorPosition": "Posisi Lantai",
        }
    )
    data_lahan["SPBU Reguler"] = (
        data_lahan["SPBU Reguler"].fillna(False).map({True: "Ya", False: "Tidak"})
    )
    data_lahan = data_lahan.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No. SPBU", "Kode Lahan"],
        kind="stable",
    ).reset_index(drop=True)

    data_mentah = mentah[
        [
            "No. SPBU",
            "LandCode",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "RentStatName",
            "Status NFR",
            "Duplikat LandCode",
            "LandArea",
            "RentalPrice",
            "LandPosition",
            "RentalPeriodName",
            "IdAgentLand_PK",
            "IdAgent_FK",
            "Address",
        ]
    ].rename(
        columns={
            "LandCode": "Kode Lahan",
            "RentStatName": "Status Sewa",
            "LandArea": "Luas (m2)",
            "RentalPrice": "Harga Sewa (Rp)",
            "LandPosition": "Posisi Lahan",
            "RentalPeriodName": "Periode Sewa",
            "Address": "Alamat",
        }
    )
    data_mentah = data_mentah.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No. SPBU", "Kode Lahan", "IdAgentLand_PK"],
        kind="stable",
    ).reset_index(drop=True)

    data_spbu_nfr = df_spbu_nfr[
        [
            "AgentNo",
            "AgentName",
            "TypeAgentName",
            "TypeOwnershipName",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "DistrinctName",
            "VillageName",
            "lat",
            "lng",
            "SoldTo",
            "Valid Lat/Lot",
            "Di Brightspace",
        ]
    ].rename(
        columns={
            "AgentNo": "No SPBU",
            "AgentName": "Nama SPBU",
            "TypeAgentName": "Tipe Agent",
            "TypeOwnershipName": "Tipe Ownership",
            "DistrinctName": "Kecamatan",
            "VillageName": "Desa/Kelurahan",
            "lat": "Latitude",
            "lng": "Longitude",
            "Valid Lat/Lot": "Lat/Lot Valid",
            "Di Brightspace": "Di Brightspace",
        }
    )
    data_spbu_nfr["Lat/Lot Valid"] = (
        data_spbu_nfr["Lat/Lot Valid"].map({True: "Ya", False: "Tidak"})
    )
    data_spbu_nfr["Di Brightspace"] = (
        data_spbu_nfr["Di Brightspace"].map({True: "Ya", False: "Tidak"})
    )
    data_spbu_nfr = data_spbu_nfr.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No SPBU"], kind="stable"
    ).reset_index(drop=True)

    tanpa_latlot_df = data_spbu_nfr.loc[
        data_spbu_nfr["Lat/Lot Valid"].eq("Tidak")
    ].copy()
    belum_bright_df = data_spbu_nfr.loc[
        data_spbu_nfr["Di Brightspace"].eq("Tidak")
    ].copy()

    top_luas = df.nlargest(50, "Luas (m2)")[
        [
            "No. SPBU",
            "LandCode",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "RentStatName",
            "Status NFR",
            "Luas (m2)",
            "Harga Sewa (Rp)",
            "Posisi Lahan",
            "Periode Sewa",
        ]
    ].rename(
        columns={
            "LandCode": "Kode Lahan",
            "RentStatName": "Status Sewa",
        }
    )

    metodologi = pd.DataFrame(
        [
            ("Sumber data", f"`{sumber_lahan.name}`, sheet `Sheet1`"),
            ("Jumlah baris sumber", f"{total_mentah:,} baris".replace(",", ".")),
            ("Jumlah lahan unik", f"{total_lahan:,} `LandCode`".replace(",", ".")),
            ("Duplikat LandCode", f"{duplikat_baris:,} baris berlebih; {duplikat_kode:,} kode punya lebih dari satu baris. Untuk analisis dipakai record dengan `IdAgentLand_PK` terbaru.".replace(",", ".")),
            ("No. SPBU", "Diambil dari prefix `LandCode` sebelum tanda `-` (contoh `11201101-IN-001` → `11201101`)."),
            ("Atribut SPBU", "Region, Provinsi, Kota/Kab, Status Level, dan Jenis Lembaga Penyalur diambil dari `Data/spbu_master.csv` berdasarkan No. SPBU."),
            ("Region", "Dibentuk dari Provinsi yang dinormalisasi lalu dipetakan ke 8 region operasional. Jika Region masih `Tidak diketahui`, dipakai digit pertama No. SPBU: 1 Sumbagut, 2 Sumbagsel, 3 JBB, 4 JBT, 5 Jatimbalinus, 6 Kalimantan, 7 Sulawesi, 8 Maluku Papua."),
            ("SPBU di luar universe", "Satu prefix `LandCode` (`2A36170`) tidak ada di universe SPBU. Barisnya tetap ada di `Data Lahan`/`Data Mentah`, tetapi tidak dihitung di `Per Region` agar total universe tetap 6.591."),
            ("Tersewa", "`RentStatName = Tersewa`; ditampilkan sebagai **Tersewa (NFR aktif)**."),
            ("Tersedia", "`RentStatName = Tersedia`; ditampilkan sebagai **Tersedia (belum NFR)**. Status administratif, bukan ukuran fisik lahan kosong."),
            ("SPBU Memiliki NFR", "SPBU dengan minimal satu lahan `Tersewa`."),
            ("SPBU Belum Memiliki NFR", "Total SPBU universe dikurangi SPBU Memiliki NFR. Termasuk SPBU yang belum punya data lahan sama sekali."),
            ("SPBU Belum NFR (Punya Lahan)", "SPBU yang sudah punya data lahan, tetapi tidak punya lahan `Tersewa`."),
            ("SPBU belum isi data lahan", "SPBU di universe operasional yang tidak muncul sama sekali di `stp_Bright_List_Lahan.xlsx`."),
            ("Cek jumlah", "`SPBU Memiliki NFR` + `SPBU Belum Memiliki NFR` = `Total SPBU`. `SPBU Belum Memiliki NFR` = `SPBU Belum NFR (Punya Lahan)` + `SPBU Tanpa Data Lahan`."),
            ("Luas", "`LandArea` dalam m². Ada outlier sangat besar (maks 2.223.360 m²), sehingga median lebih aman daripada rata-rata."),
            ("Harga", "`RentalPrice`/`HargaMulai` adalah harga sewa per baris; bukan harga per m² dan bukan nilai kontrak final."),
            ("Posisi Lahan", "`IN` = di dalam SPBU; `OU` = di luar SPBU."),
            ("Periode Sewa", "`Tahun` = per tahun; `Bulan` = per bulan."),
            ("Alamat/LandName", "Sebagian teks dari sumber ter-obfuscate; tidak dipakai untuk analisis wilayah."),
            ("Basis Data Lahan vs Data Mentah", "`Data Lahan` sudah deduplikasi per `LandCode`; `Data Mentah` memuat semua baris untuk audit."),
        ],
        columns=["Topik", "Penjelasan"],
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(output, {"in_memory": True})
    _format_sheet(
        wb,
        "Ringkasan",
        ringkasan,
        "RINGKASAN BRIGHTSPACE — LAHAN",
        f"Sumber: {sumber_lahan.name} · {total_spbu:,} SPBU · {total_lahan:,} lahan unik".replace(",", "."),
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR", "% SPBU sudah isi data lahan"),
        money_cols=("Luas total (m2)", "Median luas (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Harga Terendah (Rp)", "Median Harga (Rp)", "Harga Tertinggi (Rp)"),
        int_cols=("Jumlah SPBU unik", "SPBU di luar universe", "Jumlah lahan unik", "Total baris mentah", "Baris duplikat LandCode", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR", "SPBU Belum NFR (Punya Lahan)", "SPBU di universe", "SPBU punya data lahan", "SPBU belum isi data lahan", "SPBU Reguler belum isi data lahan", "Jumlah Region", "Jumlah Provinsi", "Jumlah Kab/Kota", "Jumlah Status Level", "Lahan > 100.000 m2"),
        widths={"Metrik": 38, "Nilai": 22, "Keterangan": 60},
        height=17,
    )
    _format_sheet(
        wb,
        "Cek Data",
        cek_data,
        "CEK DATA KHUSUS",
        "Perbandingan file analisis Brightspace vs AgentLand backend.",
        int_cols=("Jumlah Baris", "Lahan Unik", "Jumlah SPBU"),
        widths={"No": 8, "Pemeriksaan": 42, "Basis Data": 40, "Jumlah Baris": 14, "Lahan Unik": 14, "Jumlah SPBU": 14, "Catatan": 60},
        height=18,
    )
    _format_sheet(
        wb,
        "Data Lahan",
        data_lahan,
        "DATA LAHAN BRIGHTSPACE",
        "Satu baris per LandCode (record terbaru). Sudah ditambah Region.",
        money_cols=("Luas (m2)", "Harga Sewa (Rp)"),
        widths={"No. SPBU": 12, "Kode Lahan": 20, "Alamat": 45, "LandName": 24, "LandDescription": 40, "Provinsi": 20, "Kota/Kab": 20},
        height=14,
    )
    _format_sheet(
        wb,
        "Data Mentah",
        data_mentah,
        "DATA MENTAH BRIGHTSPACE",
        "Seluruh baris sumber, termasuk duplikat LandCode.",
        money_cols=("Luas (m2)", "Harga Sewa (Rp)"),
        widths={"No. SPBU": 12, "Kode Lahan": 20, "Alamat": 45, "Provinsi": 20, "Kota/Kab": 20},
        height=14,
    )
    _format_sheet(
        wb,
        "Daftar SPBU",
        spbu,
        "DAFTAR SPBU — BASIS LAHAN",
        "Satu baris per SPBU; dihitung dari lahan unik.",
        pct_cols=("Occupancy Lahan (%)", "Occupancy Luas (%)"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Harga Median (Rp)"),
        int_cols=("Jumlah Lahan", "Lahan Tersewa", "Lahan Tersedia"),
        widths={"No. SPBU": 12, "Nama SPBU": 30, "Provinsi": 20, "Kota/Kab": 20, "Status NFR": 24},
        height=14,
    )
    _format_sheet(
        wb,
        "SPBU Tanpa Data Lahan",
        tanpa_lahan_out,
        "SPBU BELUM ISI DATA LAHAN",
        f"{belum_lahan:,} SPBU di universe tidak muncul di file lahan Brightspace.".replace(",", "."),
        int_cols=(),
        widths={"No SPBU": 12, "Nama SPBU": 30, "Provinsi": 20, "Kota/Kab": 20, "Status Level": 16, "Tipe SPBU": 12, "Sumber": 14},
        height=15,
    )
    _format_sheet(
        wb,
        "Per Region",
        region,
        "ANALISIS LAHAN PER REGION",
        "SPBU Memiliki NFR + SPBU Belum Memiliki NFR = Total SPBU. % SPBU Memiliki NFR dihitung dari Total SPBU.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR", "% SPBU Punya Data Lahan"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "SPBU Tanpa Data Lahan", "Total SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR", "SPBU Belum NFR (Punya Lahan)"),
        widths={"Region": 18, "SPBU Tanpa Data Lahan": 20, "Total SPBU": 12, "SPBU Belum Memiliki NFR": 22, "SPBU Belum NFR (Punya Lahan)": 24},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Sheet1",
        sheet1,
        "SHEET1 — RINGKASAN REGION",
        "Urutan kolom mengikuti Sheet1; angka dari Per Region.",
        pct_cols=("% SPBU Punya Data Lahan", "% SPBU Memiliki NFR", "% Lahan Tersewa"),
        int_cols=("SPBU Memiliki NFR", "SPBU Belum Memiliki NFR", "SPBU", "SPBU Tanpa Data Lahan", "Total SPBU", "Lahan Tersewa", "Lahan Tersedia", "Lahan"),
        widths={"Region": 18, "SPBU Belum Memiliki NFR": 22},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Data SPBU NFR",
        data_spbu_nfr,
        "DATA SPBU NFR — LAT/LOT",
        f"{total_spbu_nfr:,} SPBU; {valid_latlot:,} lat/lot valid; {nfr_belum_bright:,} belum ada di Brightspace.".replace(",", "."),
        widths={"No SPBU": 12, "Nama SPBU": 32, "Provinsi": 20, "Kota/Kab": 20, "Kecamatan": 20, "Desa/Kelurahan": 20},
        height=14,
    )
    _format_sheet(
        wb,
        "LatLot per Region",
        latlot_region,
        "SPBU NFR — LAT/LOT PER REGION",
        "Total mengikuti SPBU_NFR.xlsx; dipecah per region.",
        pct_cols=("% Tanpa Lat/Lot", "% Belum di Brightspace"),
        int_cols=("Total SPBU NFR", "Lat/Lot Valid", "Tanpa Lat/Lot", "Sudah di Brightspace", "Belum di Brightspace"),
        widths={"Region": 18},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "LatLot per Provinsi",
        latlot_prov,
        "SPBU NFR — LAT/LOT PER PROVINSI",
        "Total mengikuti SPBU_NFR.xlsx; dipecah per provinsi.",
        pct_cols=("% Tanpa Lat/Lot", "% Belum di Brightspace"),
        int_cols=("Total SPBU NFR", "Lat/Lot Valid", "Tanpa Lat/Lot", "Sudah di Brightspace", "Belum di Brightspace"),
        widths={"Region": 18, "Provinsi": 24},
        total_row=True,
        height=16,
    )
    _format_sheet(
        wb,
        "LatLot per Kab-Kota",
        latlot_kab,
        "SPBU NFR — LAT/LOT PER KABUPATEN/KOTA",
        "Total mengikuti SPBU_NFR.xlsx; dipecah per kabupaten/kota.",
        pct_cols=("% Tanpa Lat/Lot", "% Belum di Brightspace"),
        int_cols=("Total SPBU NFR", "Lat/Lot Valid", "Tanpa Lat/Lot", "Sudah di Brightspace", "Belum di Brightspace"),
        widths={"Region": 18, "Provinsi": 24, "Kota/Kab": 26},
        total_row=True,
        height=15,
    )
    _format_sheet(
        wb,
        "SPBU Tanpa LatLot",
        tanpa_latlot_df,
        "SPBU TANPA LAT/LOT VALID",
        f"{tanpa_latlot:,} SPBU dari SPBU_NFR.xlsx.".replace(",", "."),
        widths={"No SPBU": 12, "Nama SPBU": 32, "Provinsi": 20, "Kota/Kab": 20},
        height=15,
    )
    _format_sheet(
        wb,
        "SPBU NFR Belum Brightspace",
        belum_bright_df,
        "SPBU NFR BELUM ADA DI BRIGHTSPACE",
        f"{nfr_belum_bright:,} SPBU dari SPBU_NFR.xlsx tidak ditemukan di data lahan Brightspace.".replace(",", "."),
        widths={"No SPBU": 12, "Nama SPBU": 32, "Provinsi": 20, "Kota/Kab": 20},
        height=15,
    )
    _format_sheet(
        wb,
        "Per Provinsi",
        provinsi,
        "ANALISIS LAHAN PER PROVINSI",
        "SPBU, lahan, luas, dan kelengkapan NFR per provinsi.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Region": 18, "Provinsi": 24},
        total_row=True,
        height=16,
    )
    _format_sheet(
        wb,
        "Per Kab-Kota",
        kota,
        "ANALISIS LAHAN PER KABUPATEN/KOTA",
        "SPBU, lahan, luas, dan kelengkapan NFR per kabupaten/kota.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Region": 18, "Provinsi": 24, "Kota/Kab": 26},
        total_row=True,
        height=15,
    )
    _format_sheet(
        wb,
        "Per Status Level",
        level,
        "ANALISIS LAHAN PER STATUS LEVEL",
        "Sebaran lahan dan SPBU menurut Status Level.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Status Level": 20},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Per Posisi Lahan",
        posisi,
        "ANALISIS LAHAN PER POSISI",
        "IN = di dalam SPBU; OU = di luar SPBU. Satu SPBU bisa muncul di kedua posisi.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Posisi Lahan": 24},
        total_row=True,
        height=18,
    )
    _format_sheet(
        wb,
        "Per Periode Sewa",
        periode,
        "ANALISIS LAHAN PER PERIODE SEWA",
        "Tahun = per tahun; Bulan = per bulan. Satu SPBU bisa punya keduanya.",
        pct_cols=("% Lahan Tersewa", "% Luas Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Luas Total (m2)", "Luas Tersewa (m2)", "Luas Tersedia (m2)", "Median Luas (m2)"),
        int_cols=("SPBU", "Lahan", "Lahan Tersewa", "Lahan Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Periode Sewa": 20},
        total_row=True,
        height=18,
    )
    _format_sheet(
        wb,
        "Harga per Region",
        harga_region,
        "ANALISIS HARGA SEWA PER REGION",
        "Berdasarkan `RentalPrice` pada lahan unik.",
        money_cols=("Harga Terendah", "Median Harga", "Rata-rata Harga", "Harga Tertinggi"),
        int_cols=("Jumlah Lahan",),
        widths={"Region": 18},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Harga per Status",
        harga_status,
        "ANALISIS HARGA SEWA PER STATUS",
        "Berdasarkan `RentalPrice` pada lahan unik.",
        money_cols=("Harga Terendah", "Median Harga", "Rata-rata Harga", "Harga Tertinggi"),
        int_cols=("Jumlah Lahan",),
        widths={"Status NFR": 24},
        total_row=True,
        height=18,
    )
    _format_sheet(
        wb,
        "Top 50 Lahan Terluas",
        top_luas,
        "TOP 50 LAHAN TERLUAS",
        "Perlu dicek karena sebagian nilai luas sangat besar.",
        money_cols=("Luas (m2)", "Harga Sewa (Rp)"),
        widths={"No. SPBU": 12, "Kode Lahan": 20, "Provinsi": 20, "Kota/Kab": 20},
        height=15,
    )
    _format_sheet(
        wb,
        "Metodologi",
        metodologi,
        "METODOLOGI & DEFINISI",
        "Cara membaca dan menghitung angka pada workbook ini.",
        widths={"Topik": 32, "Penjelasan": 115},
        height=44,
    )
    wb.close()

    print(f"Output: {output} ({output.stat().st_size / 1e6:.2f} MB)")
    print(
        f"SPBU: {total_spbu:,} | Lahan unik: {total_lahan:,} | "
        f"Tersewa: {tersewa:,} | Tersedia: {tersedia:,}"
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SUMBER_LAHAN)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(sumber_lahan=args.source, output=args.output)
