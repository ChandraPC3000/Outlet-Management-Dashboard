"""Bangun analisis Excel lengkap dari file Brightspace `stp_Bright_List_SPBU.xlsx`.

Sumber:
  F:/stp_Bright_List_SPBU.xlsx (sheet `Sheet1`)

Output:
  F:/Analisis_Brightspace_List_SPBU_07-December-2026.xlsx

Sheet:
  Ringkasan, Data, Daftar SPBU, Per Region, Per Provinsi, Per Kab-Kota,
  Per Status Level, Harga per Region, Harga per Status, Metodologi
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import xlsxwriter  # noqa: E402

from src.occupancy_export import REGION_ORDER, _region_dari_provinsi  # noqa: E402
from src.wilayah import normalisasi_kota, normalisasi_provinsi  # noqa: E402

SUMBER = Path(r"F:/stp_Bright_List_SPBU.xlsx")
OUTPUT = Path(r"F:/Analisis_Brightspace_List_SPBU_07-December-2026.xlsx")

STATUS_TERSEWA = "Tersewa (NFR aktif)"
STATUS_TERSEDIA = "Tersedia (belum NFR)"


def _siapkan_data(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Sheet1", dtype={"AgentNo": str})
    df.columns = [str(c).strip() for c in df.columns]
    df["AgentNo"] = df["AgentNo"].astype("string").str.strip()
    df["Provinsi"] = df["ProvinceName"].map(normalisasi_provinsi)
    df["Kota/Kab"] = df["RegencyName"].map(normalisasi_kota)
    df["Region"] = df["Provinsi"].map(_region_dari_provinsi).fillna("Tidak diketahui")
    df["Status Level"] = (
        df["StatusLevelName"]
        .fillna("Tidak diketahui")
        .replace({"-": "Tidak diketahui"})
        .astype("string")
        .str.strip()
    )
    df["Status NFR"] = df["RentStatName"].map(
        {"Tersewa": STATUS_TERSEWA, "Tersedia": STATUS_TERSEDIA}
    ).fillna(df["RentStatName"])
    df["Rentang Harga (Rp)"] = (
        pd.to_numeric(df["maxprice"], errors="coerce")
        - pd.to_numeric(df["minprice"], errors="coerce")
    )
    for col in ("minprice", "maxprice", "lat", "lng"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _ringkas_spbu(df: pd.DataFrame) -> pd.DataFrame:
    spbu = (
        df.groupby("AgentNo", dropna=False)
        .agg(
            **{
                "ID Agent": ("IdAgent_PK", "first"),
                "Region": ("Region", "first"),
                "Provinsi": ("Provinsi", "first"),
                "Kota/Kab": ("Kota/Kab", "first"),
                "Status Level": ("Status Level", "first"),
                "Tipe Agent": ("TypeAgentName", "first"),
                "Latitude": ("lat", "first"),
                "Longitude": ("lng", "first"),
                "Jumlah Baris": ("RentStatName", "size"),
                "Baris Tersewa": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersewa").sum()),
                ),
                "Baris Tersedia": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersedia").sum()),
                ),
                "Harga Min (Rp)": ("minprice", "min"),
                "Harga Max (Rp)": ("maxprice", "max"),
            }
        )
        .reset_index()
    )
    spbu["Memiliki NFR"] = np.where(spbu["Baris Tersewa"] > 0, "Ya", "Tidak")
    spbu["Status NFR"] = np.where(
        spbu["Baris Tersewa"] > 0,
        "SPBU Memiliki NFR",
        "SPBU Belum Memiliki NFR",
    )
    return spbu


def _ringkas_dimensi(df: pd.DataFrame, dimensi: list[str]) -> pd.DataFrame:
    grouped = (
        df.groupby(dimensi, dropna=False)
        .agg(
            **{
                "SPBU": ("AgentNo", "nunique"),
                "Baris": ("RentStatName", "size"),
                "Baris Tersewa": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersewa").sum()),
                ),
                "Baris Tersedia": (
                    "RentStatName",
                    lambda s: int(s.eq("Tersedia").sum()),
                ),
            }
        )
        .reset_index()
    )
    memiliki = (
        df.loc[df["RentStatName"].eq("Tersewa")]
        .groupby(dimensi)["AgentNo"]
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
    grouped["% Baris Tersewa"] = (
        grouped["Baris Tersewa"] / grouped["Baris"].replace(0, np.nan)
    )
    grouped["% SPBU Memiliki NFR"] = (
        grouped["SPBU Memiliki NFR"] / grouped["SPBU"].replace(0, np.nan)
    )
    return grouped


def _total_baris(df: pd.DataFrame, label_col: str = "Region") -> pd.DataFrame:
    """Tambahkan baris Grand Total di bawah tabel ringkasan."""
    total = {col: np.nan for col in df.columns}
    total[label_col] = "Grand Total"
    for col in (
        "SPBU",
        "Baris",
        "Baris Tersewa",
        "Baris Tersedia",
        "SPBU Memiliki NFR",
        "SPBU Belum Memiliki NFR",
        "Jumlah Baris",
    ):
        if col in df.columns:
            total[col] = int(df[col].sum())
    if {"Baris Tersewa", "Baris"}.issubset(df.columns):
        total["% Baris Tersewa"] = (
            total["Baris Tersewa"] / total["Baris"] if total["Baris"] else 0
        )
    if {"SPBU Memiliki NFR", "SPBU"}.issubset(df.columns):
        total["% SPBU Memiliki NFR"] = (
            total["SPBU Memiliki NFR"] / total["SPBU"] if total["SPBU"] else 0
        )
    return pd.concat([df, pd.DataFrame([total])], ignore_index=True)


def _total_harga(tabel: pd.DataFrame, df: pd.DataFrame, label_col: str) -> pd.DataFrame:
    """Baris Grand Total untuk tabel harga, dihitung dari data mentah."""
    total = {col: np.nan for col in tabel.columns}
    total[label_col] = "Grand Total"
    total["Jumlah Baris"] = int(len(df))
    total["Harga Min Terendah"] = float(df["minprice"].min())
    total["Median Harga Min"] = float(df["minprice"].median())
    total["Rata-rata Harga Min"] = float(df["minprice"].mean())
    total["Median Harga Max"] = float(df["maxprice"].median())
    total["Rata-rata Harga Max"] = float(df["maxprice"].mean())
    total["Harga Max Tertinggi"] = float(df["maxprice"].max())
    return pd.concat([tabel, pd.DataFrame([total])], ignore_index=True)


def _format_sheet(
    workbook: xlsxwriter.Workbook,
    name: str,
    df: pd.DataFrame,
    title: str,
    subtitle: str = "",
    pct_cols: tuple[str, ...] = (),
    money_cols: tuple[str, ...] = (),
    int_cols: tuple[str, ...] = (),
    widths: dict[str, int] | None = None,
    total_row: bool = False,
    height: int = 15,
) -> None:
    ws = workbook.add_worksheet(name[:31])
    widths = widths or {}

    fmt_title = workbook.add_format(
        {"bold": True, "font_size": 14, "font_color": "#1F4E78"}
    )
    fmt_sub = workbook.add_format(
        {"italic": True, "font_size": 9, "font_color": "#595959"}
    )
    fmt_header = workbook.add_format(
        {
            "bold": True,
            "font_color": "#FFFFFF",
            "bg_color": "#1F4E78",
            "border": 1,
            "border_color": "#BFBFBF",
            "align": "center",
            "valign": "vcenter",
            "text_wrap": True,
        }
    )
    fmt_text = workbook.add_format(
        {"border": 1, "border_color": "#D9D9D9", "valign": "top", "text_wrap": True}
    )
    fmt_int = workbook.add_format(
        {
            "border": 1,
            "border_color": "#D9D9D9",
            "num_format": "#,##0",
            "valign": "top",
        }
    )
    fmt_money = workbook.add_format(
        {
            "border": 1,
            "border_color": "#D9D9D9",
            "num_format": "#,##0",
            "valign": "top",
        }
    )
    fmt_dec = workbook.add_format(
        {
            "border": 1,
            "border_color": "#D9D9D9",
            "num_format": "#,##0.00",
            "valign": "top",
        }
    )
    fmt_pct = workbook.add_format(
        {
            "border": 1,
            "border_color": "#D9D9D9",
            "num_format": "0.0%",
            "valign": "top",
        }
    )
    fmt_total = workbook.add_format(
        {
            "bold": True,
            "bg_color": "#D9E1F2",
            "border": 1,
            "border_color": "#BFBFBF",
            "valign": "top",
        }
    )
    fmt_total_num = workbook.add_format(
        {
            "bold": True,
            "bg_color": "#D9E1F2",
            "border": 1,
            "border_color": "#BFBFBF",
            "num_format": "#,##0",
            "valign": "top",
        }
    )
    fmt_total_pct = workbook.add_format(
        {
            "bold": True,
            "bg_color": "#D9E1F2",
            "border": 1,
            "border_color": "#BFBFBF",
            "num_format": "0.0%",
            "valign": "top",
        }
    )

    last_col = max(len(df.columns) - 1, 1)
    ws.merge_range(0, 0, 0, last_col, title, fmt_title)
    ws.set_row(0, 22)
    row = 1
    if subtitle:
        ws.merge_range(row, 0, row, last_col, subtitle, fmt_sub)
        ws.set_row(row, 28)
        row += 1
    header_row = row
    for col_idx, col_name in enumerate(df.columns):
        ws.write(header_row, col_idx, str(col_name), fmt_header)
        ws.set_column(
            col_idx,
            col_idx,
            widths.get(str(col_name), min(max(12, len(str(col_name)) + 2), 34)),
        )

    is_total = pd.Series(False, index=df.index)
    if total_row and len(df):
        is_total.iloc[-1] = str(df.iloc[-1, 0]).strip().lower().startswith("grand total")

    for i, (_, data_row) in enumerate(df.iterrows(), start=header_row + 1):
        total = bool(is_total.iloc[i - header_row - 1])
        for col_idx, col_name in enumerate(df.columns):
            value = data_row[col_name]
            name = str(col_name)
            if pd.isna(value):
                ws.write_blank(i, col_idx, None, fmt_total if total else fmt_text)
                continue
            if total:
                if name in pct_cols:
                    ws.write_number(i, col_idx, float(value), fmt_total_pct)
                elif name in money_cols or name in int_cols:
                    ws.write_number(i, col_idx, float(value), fmt_total_num)
                else:
                    ws.write_string(i, col_idx, str(value), fmt_total)
                continue
            if name in pct_cols:
                ws.write_number(i, col_idx, float(value), fmt_pct)
            elif name in money_cols:
                ws.write_number(i, col_idx, float(value), fmt_money)
            elif name in int_cols:
                ws.write_number(i, col_idx, int(value), fmt_int)
            elif isinstance(value, (int, np.integer)):
                ws.write_number(i, col_idx, int(value), fmt_int)
            elif isinstance(value, (float, np.floating)):
                ws.write_number(i, col_idx, float(value), fmt_dec)
            else:
                ws.write_string(i, col_idx, str(value), fmt_text)
        ws.set_row(i, height)

    last_row = header_row + len(df)
    ws.freeze_panes(header_row + 1, 0)
    if len(df.columns):
        ws.autofilter(header_row, 0, last_row, len(df.columns) - 1)


def build(path: Path = SUMBER, output: Path = OUTPUT) -> Path:
    df = _siapkan_data(path)
    spbu = _ringkas_spbu(df)

    total_spbu = int(spbu["AgentNo"].nunique())
    total_baris = len(df)
    baris_tersewa = int(df["RentStatName"].eq("Tersewa").sum())
    baris_tersedia = int(df["RentStatName"].eq("Tersedia").sum())
    memiliki = int((spbu["Baris Tersewa"] > 0).sum())
    belum = total_spbu - memiliki
    keduanya = int(
        ((spbu["Baris Tersewa"] > 0) & (spbu["Baris Tersedia"] > 0)).sum()
    )

    region = _ringkas_dimensi(df, ["Region"])
    region["_urut"] = region["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    region = region.sort_values(["_urut", "SPBU"], ascending=[True, False]).drop(
        columns="_urut"
    )
    region = _total_baris(region, "Region")

    provinsi = _ringkas_dimensi(df, ["Region", "Provinsi"])
    provinsi["_urut"] = provinsi["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    provinsi = provinsi.sort_values(
        ["_urut", "SPBU"], ascending=[True, False]
    ).drop(columns="_urut")
    provinsi = _total_baris(provinsi, "Region")

    kota = _ringkas_dimensi(df, ["Region", "Provinsi", "Kota/Kab"])
    kota["_urut"] = kota["Region"].map({r: i for i, r in enumerate(REGION_ORDER)})
    kota = kota.sort_values(
        ["_urut", "SPBU"], ascending=[True, False]
    ).drop(columns="_urut")
    kota = _total_baris(kota, "Region")

    level = _ringkas_dimensi(df, ["Status Level"])
    level = level.sort_values("SPBU", ascending=False)
    level = _total_baris(level, "Status Level")

    harga_region = (
        df.groupby("Region", dropna=False)
        .agg(
            **{
                "Jumlah Baris": ("AgentNo", "size"),
                "Harga Min Terendah": ("minprice", "min"),
                "Median Harga Min": ("minprice", "median"),
                "Rata-rata Harga Min": ("minprice", "mean"),
                "Median Harga Max": ("maxprice", "median"),
                "Rata-rata Harga Max": ("maxprice", "mean"),
                "Harga Max Tertinggi": ("maxprice", "max"),
            }
        )
        .reset_index()
    )
    harga_region["_urut"] = harga_region["Region"].map(
        {r: i for i, r in enumerate(REGION_ORDER)}
    )
    harga_region = harga_region.sort_values(["_urut", "Region"]).drop(columns="_urut")
    harga_region = _total_harga(harga_region, df, "Region")

    harga_status = (
        df.groupby("Status NFR", dropna=False)
        .agg(
            **{
                "Jumlah Baris": ("AgentNo", "size"),
                "Harga Min Terendah": ("minprice", "min"),
                "Median Harga Min": ("minprice", "median"),
                "Rata-rata Harga Min": ("minprice", "mean"),
                "Median Harga Max": ("maxprice", "median"),
                "Rata-rata Harga Max": ("maxprice", "mean"),
                "Harga Max Tertinggi": ("maxprice", "max"),
            }
        )
        .reset_index()
    )
    harga_status = _total_harga(harga_status, df, "Status NFR")

    top_region = region[region["Region"].ne("Grand Total")].sort_values(
        "SPBU", ascending=False
    ).iloc[0]
    top_prov = provinsi[provinsi["Provinsi"].notna()].sort_values(
        "SPBU", ascending=False
    ).iloc[0]
    top_kota = kota[kota["Kota/Kab"].notna()].sort_values(
        "SPBU", ascending=False
    ).iloc[0]
    top_level = level[level["Status Level"].ne("Grand Total")].sort_values(
        "SPBU", ascending=False
    ).iloc[0]

    ringkasan = pd.DataFrame(
        [
            ("Jumlah SPBU unik", total_spbu, "AgentNo unik"),
            ("Total baris status", total_baris, "Satu SPBU bisa punya baris Tersewa + Tersedia"),
            ("Baris Tersewa", baris_tersewa, STATUS_TERSEWA),
            ("Baris Tersedia", baris_tersedia, STATUS_TERSEDIA),
            ("% Baris Tersewa", baris_tersewa / total_baris if total_baris else 0, "Tersewa ÷ total baris"),
            ("SPBU Memiliki NFR", memiliki, "Punya minimal 1 baris Tersewa"),
            ("SPBU Belum Memiliki NFR", belum, "Tidak punya baris Tersewa"),
            ("% SPBU Memiliki NFR", memiliki / total_spbu if total_spbu else 0, "SPBU memiliki NFR ÷ total SPBU"),
            ("SPBU punya baris Tersedia", int((spbu["Baris Tersedia"] > 0).sum()), "Bisa juga punya Tersewa"),
            ("SPBU punya Tersewa + Tersedia", keduanya, "Dua baris status"),
            ("Jumlah Region", int(df["Region"].nunique()), "8 region operasional"),
            ("Jumlah Provinsi", int(df["Provinsi"].nunique()), ""),
            ("Jumlah Kab/Kota", int(df["Kota/Kab"].nunique()), ""),
            ("Jumlah Status Level", int(df["Status Level"].nunique()), ""),
            ("Harga Min terendah (Rp)", float(df["minprice"].min()), "Seluruh baris"),
            ("Median Harga Min (Rp)", float(df["minprice"].median()), "Seluruh baris"),
            ("Median Harga Max (Rp)", float(df["maxprice"].median()), "Seluruh baris"),
            ("Harga Max tertinggi (Rp)", float(df["maxprice"].max()), "Seluruh baris"),
            ("Region dengan SPBU terbanyak", f"{top_region['Region']} ({int(top_region['SPBU']):,})".replace(",", "."), ""),
            ("Provinsi dengan SPBU terbanyak", f"{top_prov['Provinsi']} ({int(top_prov['SPBU']):,})".replace(",", "."), ""),
            ("Kab/Kota dengan SPBU terbanyak", f"{top_kota['Kota/Kab']} ({int(top_kota['SPBU']):,})".replace(",", "."), ""),
            ("Status Level dengan SPBU terbanyak", f"{top_level['Status Level']} ({int(top_level['SPBU']):,})".replace(",", "."), ""),
        ],
        columns=["Metrik", "Nilai", "Keterangan"],
    )

    data = df[
        [
            "AgentNo",
            "IdAgent_PK",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "Status Level",
            "TypeAgentName",
            "RentStatName",
            "Status NFR",
            "minprice",
            "maxprice",
            "Rentang Harga (Rp)",
            "lat",
            "lng",
            "Address",
            "IdProvince_FK",
            "IdRegency_FK",
            "IdProvinceKemitraan_FK",
            "IdRegencyKemitraan_FK",
            "NearMe",
        ]
    ].rename(
        columns={
            "AgentNo": "No SPBU",
            "IdAgent_PK": "ID Agent",
            "TypeAgentName": "Tipe Agent",
            "RentStatName": "Status Sewa",
            "minprice": "Harga Min (Rp)",
            "maxprice": "Harga Max (Rp)",
            "lat": "Latitude",
            "lng": "Longitude",
            "Address": "Alamat",
            "IdProvince_FK": "ID Provinsi",
            "IdRegency_FK": "ID Kab/Kota",
            "IdProvinceKemitraan_FK": "ID Provinsi Kemitraan",
            "IdRegencyKemitraan_FK": "ID Kab/Kota Kemitraan",
        }
    )
    data = data.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No SPBU", "Status Sewa"],
        kind="stable",
    ).reset_index(drop=True)

    spbu_out = spbu[
        [
            "AgentNo",
            "ID Agent",
            "Region",
            "Provinsi",
            "Kota/Kab",
            "Status Level",
            "Tipe Agent",
            "Jumlah Baris",
            "Baris Tersewa",
            "Baris Tersedia",
            "Status NFR",
            "Harga Min (Rp)",
            "Harga Max (Rp)",
            "Latitude",
            "Longitude",
        ]
    ].rename(columns={"AgentNo": "No SPBU"})
    spbu_out = spbu_out.sort_values(
        ["Region", "Provinsi", "Kota/Kab", "No SPBU"], kind="stable"
    )

    metodologi = pd.DataFrame(
        [
            ("Sumber data", f"`{path.name}`, sheet `Sheet1`"),
            ("Jumlah baris sumber", f"{total_baris:,} baris; {total_spbu:,} SPBU unik".replace(",", ".")),
            ("Definisi SPBU", "Satu `AgentNo` unik. Satu SPBU bisa memiliki lebih dari satu baris status."),
            ("Definisi baris", "Satu baris = satu status sewa (`Tersewa` atau `Tersedia`) untuk SPBU tersebut."),
            ("Tersewa", "Status `RentStatName = Tersewa`; ditampilkan sebagai **Tersewa (NFR aktif)**."),
            ("Tersedia", "Status `RentStatName = Tersedia`; ditampilkan sebagai **Tersedia (belum NFR)**. Status administratif, bukan ukuran fisik lahan kosong."),
            ("SPBU Memiliki NFR", "SPBU dengan minimal satu baris `Tersewa`."),
            ("SPBU Belum Memiliki NFR", "SPBU yang tidak punya baris `Tersewa` (biasanya hanya `Tersedia`)."),
            ("Region", "Ditambahkan dari `ProvinceName` yang dinormalisasi, lalu dipetakan ke 8 region: Sumbagut, Sumbagsel, JBB, JBT, Jatimbalinus, Kalimantan, Sulawesi, Maluku Papua."),
            ("Provinsi/Kab-Kota", "`ProvinceName` dan `RegencyName` dinormalisasi agar varian ejaan tidak terpecah."),
            ("Harga", "`minprice`/`maxprice` adalah rentang harga sewa pada baris. Bukan harga per m² dan bukan nilai kontrak final."),
            ("Koordinat", "`lat`/`lng` dari sumber; berguna untuk pemetaan."),
            ("Alamat", "Kolom `Address` dari sumber tampak ter-obfuscate; tidak dipakai untuk analisis wilayah."),
            ("Catatan pembanding", "Angka baris dan angka SPBU berbeda basis. Jangan membandingkan `Baris Tersewa` dengan `SPBU Memiliki NFR` tanpa memperhatikan definisinya."),
        ],
        columns=["Topik", "Penjelasan"],
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    wb = xlsxwriter.Workbook(output, {"in_memory": True})
    _format_sheet(
        wb,
        "Ringkasan",
        ringkasan,
        "RINGKASAN BRIGHTSPACE — LIST SPBU",
        f"Sumber: {path.name} · {total_spbu:,} SPBU · {total_baris:,} baris status".replace(",", "."),
        pct_cols=("% Baris Tersewa", "% SPBU Memiliki NFR"),
        money_cols=("Harga Min terendah (Rp)", "Median Harga Min (Rp)", "Median Harga Max (Rp)", "Harga Max tertinggi (Rp)"),
        int_cols=("Jumlah SPBU unik", "Total baris status", "Baris Tersewa", "Baris Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR", "SPBU punya baris Tersedia", "SPBU punya Tersewa + Tersedia", "Jumlah Region", "Jumlah Provinsi", "Jumlah Kab/Kota", "Jumlah Status Level"),
        widths={"Metrik": 38, "Nilai": 22, "Keterangan": 58},
        height=17,
    )
    _format_sheet(
        wb,
        "Data",
        data,
        "DATA BRIGHTSPACE — LIST SPBU",
        "Semua baris status, sudah ditambah kolom Region.",
        money_cols=("Harga Min (Rp)", "Harga Max (Rp)", "Rentang Harga (Rp)"),
        widths={"No SPBU": 12, "ID Agent": 10, "Alamat": 48, "Provinsi": 20, "Kota/Kab": 20, "Status Level": 14, "Status NFR": 22},
        height=14,
    )
    _format_sheet(
        wb,
        "Daftar SPBU",
        spbu_out,
        "DAFTAR SPBU",
        "Satu baris per SPBU; status Tersewa/Tersedia dihitung dari baris.",
        money_cols=("Harga Min (Rp)", "Harga Max (Rp)"),
        int_cols=("Jumlah Baris", "Baris Tersewa", "Baris Tersedia"),
        widths={"No SPBU": 12, "ID Agent": 10, "Provinsi": 20, "Kota/Kab": 20, "Status NFR": 24},
        height=14,
    )
    _format_sheet(
        wb,
        "Per Region",
        region,
        "ANALISIS PER REGION",
        "SPBU, baris status, dan kelengkapan NFR per region.",
        pct_cols=("% Baris Tersewa", "% SPBU Memiliki NFR"),
        int_cols=("SPBU", "Baris", "Baris Tersewa", "Baris Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Region": 18},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Per Provinsi",
        provinsi,
        "ANALISIS PER PROVINSI",
        "SPBU, baris status, dan kelengkapan NFR per provinsi.",
        pct_cols=("% Baris Tersewa", "% SPBU Memiliki NFR"),
        int_cols=("SPBU", "Baris", "Baris Tersewa", "Baris Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Region": 18, "Provinsi": 24},
        total_row=True,
        height=16,
    )
    _format_sheet(
        wb,
        "Per Kab-Kota",
        kota,
        "ANALISIS PER KABUPATEN/KOTA",
        "SPBU, baris status, dan kelengkapan NFR per kabupaten/kota.",
        pct_cols=("% Baris Tersewa", "% SPBU Memiliki NFR"),
        int_cols=("SPBU", "Baris", "Baris Tersewa", "Baris Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Region": 18, "Provinsi": 24, "Kota/Kab": 26},
        total_row=True,
        height=15,
    )
    _format_sheet(
        wb,
        "Per Status Level",
        level,
        "ANALISIS PER STATUS LEVEL",
        "Sebaran SPBU dan baris status menurut Status Level.",
        pct_cols=("% Baris Tersewa", "% SPBU Memiliki NFR"),
        int_cols=("SPBU", "Baris", "Baris Tersewa", "Baris Tersedia", "SPBU Memiliki NFR", "SPBU Belum Memiliki NFR"),
        widths={"Status Level": 20},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Harga per Region",
        harga_region,
        "ANALISIS HARGA SEWA PER REGION",
        "Berdasarkan `minprice` dan `maxprice` pada setiap baris.",
        money_cols=("Harga Min Terendah", "Median Harga Min", "Rata-rata Harga Min", "Median Harga Max", "Rata-rata Harga Max", "Harga Max Tertinggi"),
        int_cols=("Jumlah Baris",),
        widths={"Region": 18},
        total_row=True,
        height=17,
    )
    _format_sheet(
        wb,
        "Harga per Status",
        harga_status,
        "ANALISIS HARGA SEWA PER STATUS",
        "Berdasarkan `minprice` dan `maxprice` pada setiap baris.",
        money_cols=("Harga Min Terendah", "Median Harga Min", "Rata-rata Harga Min", "Median Harga Max", "Rata-rata Harga Max", "Harga Max Tertinggi"),
        int_cols=("Jumlah Baris",),
        widths={"Status NFR": 24},
        total_row=True,
        height=18,
    )
    _format_sheet(
        wb,
        "Metodologi",
        metodologi,
        "METODOLOGI & DEFINISI",
        "Cara membaca dan menghitung angka pada workbook ini.",
        widths={"Topik": 30, "Penjelasan": 115},
        height=42,
    )
    wb.close()

    print(f"Output: {output} ({output.stat().st_size / 1e6:.2f} MB)")
    print(f"SPBU: {total_spbu:,} | Baris: {total_baris:,} | Tersewa: {baris_tersewa:,} | Tersedia: {baris_tersedia:,}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SUMBER)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(path=args.source, output=args.output)
