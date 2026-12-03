"""UI Rekomendasi NFR per SPBU, dipakai di tab LOKASI Intelligence."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.excel_export import build_workbook
from src.config import IZIN_SNAPSHOT
from src.formatting import format_angka
from src.rekomendasi import (
    load_bvt_spbu,
    load_tenant_nfr,
    rekomendasi_spbu,
    ringkasan_semua_spbu,
)


@st.cache_data(show_spinner="Menyiapkan Excel rekomendasi SPBU...")
def _excel_spbu(spbu: str, row: dict, blue: pd.DataFrame, red: pd.DataFrame, ex: pd.DataFrame) -> bytes:
    aktif = int(ex["Status"].fillna("").eq("Beroperasi").sum())
    berakhir = int(ex["Status"].fillna("").eq("Telah Berakhir").sum())
    terbit = int(ex["Status"].fillna("").eq("Terbit").sum())
    ringkasan = pd.DataFrame(
        [
            ("No SPBU", spbu),
            ("Nama SPBU", row.get("Nama SPBU")),
            ("Provinsi", row.get("Provinsi")),
            ("Kota/Kabupaten", row.get("Kota/Kabupaten")),
            ("Kecamatan", row.get("Kecamatan")),
            ("Desa/Kelurahan", row.get("Desa/Kelurahan")),
            ("Road Type", row.get("Road Type")),
            ("Kelas BVT", row.get("Kelas BVT")),
            ("Blue Ocean Score (%)", row.get("Blue Ocean Score (%)")),
            ("Red Count", row.get("Red Count")),
            ("Blue Count", row.get("Blue Count")),
            ("Tenant Aktif", aktif),
            ("Tenant Berakhir", berakhir),
            ("Tenant Baru Terbit", terbit),
            ("Top 3 Blue Ocean", ", ".join(blue["Kategori BVT"].head(3).tolist())),
            ("Top 3 Red Ocean", ", ".join(red["Kategori BVT"].head(3).tolist())),
        ],
        columns=["Metrik", "Nilai"],
    )
    existing_out = ex[[
        "Nama Brand", "Nama Tenant", "Kategori", "Sub Kategori", "Status",
        "Tgl Mulai Sewa Lahan", "Tgl Akhir Sewa Lahan", "Aksi",
    ]].rename(columns={
        "Nama Brand": "Brand/Tenant",
        "Nama Tenant": "Nama Perusahaan",
        "Tgl Mulai Sewa Lahan": "Mulai Sewa",
        "Tgl Akhir Sewa Lahan": "Akhir Sewa",
    })
    for col in ("Mulai Sewa", "Akhir Sewa"):
        existing_out[col] = pd.to_datetime(existing_out[col], errors="coerce").dt.strftime("%d/%m/%Y")
    existing_out["Mulai Sewa"] = existing_out["Mulai Sewa"].fillna("-")
    existing_out["Akhir Sewa"] = existing_out["Akhir Sewa"].fillna("-")

    metodologi = pd.DataFrame(
        [
            ("Definisi", "Penjelasan"),
            ("BVT", "Best Use Recommendation: daftar kategori usaha yang cocok di sekitar SPBU."),
            ("Red Ocean", "Pasar sudah ramai; jumlah usaha sejenis di sekitar SPBU sudah banyak."),
            ("Blue Ocean", "Pasar masih sepi pesaing; peluang untuk tenant baru."),
            ("Tenant di SPBU Ini", "Brand/tenant yang sudah ada di SPBU tersebut."),
            ("Contoh di SPBU Lain", "Brand/tenant dengan kategori serupa di SPBU Pertamina lain (benchmark)."),
            ("Status", "Beroperasi = aktif; Telah Berakhir = kontrak habis (extend/relokasi); Terbit = izin prinsip baru."),
            ("Sumber", f"BVT per SPBU + Pengajuan NFR Izin Prinsip {IZIN_SNAPSHOT:%d %B %Y}."),
            ("Batasan", "BVT aplikasi berupa daftar kategori; gap Actual/Expected hanya untuk 5 SPBU dengan file detail."),
        ],
        columns=["Definisi", "Penjelasan"],
    )
    return build_workbook({
        "Ringkasan": ringkasan,
        "Tenant Existing": existing_out,
        "Peluang Blue Ocean": blue,
        "Hindari Red Ocean": red,
        "Metodologi": metodologi,
    })


@st.cache_data(show_spinner="Menyiapkan rekomendasi semua SPBU...")
def _excel_semua() -> bytes:
    summary = ringkasan_semua_spbu(load_bvt_spbu(), load_tenant_nfr())
    return build_workbook({"Rekomendasi Semua SPBU": summary})


def render_rekomendasi_nfr() -> None:
    bvt = load_bvt_spbu()
    tenants = load_tenant_nfr()

    st.subheader("Rekomendasi NFR per SPBU")
    st.caption(
        "Gabungan **BVT (Red/Blue Ocean)** dengan **tenant existing, telah berakhir, dan baru terbit** "
        "dari Pengajuan NFR Izin Prinsip "
        f"{IZIN_SNAPSHOT:%d %B %Y}."
    )
    st.info(
        "BVT di aplikasi berisi daftar kategori Red/Blue Ocean per SPBU. "
        "Gap Actual/Expected hanya tersedia untuk 5 SPBU yang file detailnya diunggah. "
        "Untuk SPBU lain, rekomendasi memakai urutan kategori BVT + tenant existing/jaringan."
    )

    provinsi = st.selectbox(
        "Provinsi",
        sorted(bvt["Provinsi"].dropna().astype(str).unique()),
        key="rekom_prov",
    )
    d = bvt[bvt["Provinsi"].astype(str).eq(provinsi)].copy()
    d["_label"] = d.apply(
        lambda r: f"{r['No. SPBU']} - {r.get('Nama SPBU', '')} ({r.get('Kota/Kabupaten', '')})",
        axis=1,
    )
    choice = st.selectbox("Pilih SPBU", d["_label"].tolist(), key="rekom_spbu")
    spbu = str(choice).split(" - ")[0].strip()
    row = d[d["No. SPBU"].astype(str).eq(spbu)].iloc[0].to_dict()

    ex = tenants[tenants["No. SPBU"].astype(str).eq(spbu)].copy()
    ex["Status"] = ex["Status"].fillna("").astype(str)
    aktif = int(ex["Status"].eq("Beroperasi").sum())
    berakhir = int(ex["Status"].eq("Telah Berakhir").sum())
    terbit = int(ex["Status"].eq("Terbit").sum())

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Kelas BVT", str(row.get("Kelas BVT") or "-"))
    _score = row.get("Blue Ocean Score (%)")
    k2.metric("Blue Ocean Score", f"{float(_score):.0f}%" if pd.notna(_score) else "-")
    k3.metric("Red Ocean", format_angka(row.get("Red Count", 0)))
    k4.metric("Blue Ocean", format_angka(row.get("Blue Count", 0)))
    k5.metric("Tenant Aktif", format_angka(aktif))
    k6.metric("Tenant Berakhir", format_angka(berakhir))

    st.caption(
        f"{row.get('Nama SPBU', '-')} · {row.get('Kecamatan', '-')}, {row.get('Kota/Kabupaten', '-')}, "
        f"{row.get('Provinsi', '-')} · {row.get('Road Type', '-')} · "
        f"Tenant baru terbit: {format_angka(terbit)}."
    )

    st.subheader("1. Tenant yang sudah ada")
    if ex.empty:
        st.info(
            "Belum ada tenant NFR di file izin prinsip untuk SPBU ini. "
            "Semua rekomendasi di bawah adalah peluang baru."
        )
    else:
        show = ex[[
            "Nama Brand", "Nama Tenant", "Kategori", "Sub Kategori", "Status",
            "Tgl Mulai Sewa Lahan", "Tgl Akhir Sewa Lahan", "Aksi",
        ]].rename(columns={
            "Nama Brand": "Brand/Tenant",
            "Nama Tenant": "Nama Perusahaan",
            "Tgl Mulai Sewa Lahan": "Mulai Sewa",
            "Tgl Akhir Sewa Lahan": "Akhir Sewa",
        })
        st.dataframe(show, use_container_width=True, hide_index=True)

    blue_df, red_df = rekomendasi_spbu(spbu, row)

    st.subheader("2. Peluang Blue Ocean")
    st.caption("Kategori yang masih sedikit di sekitar SPBU. Urutan mengikuti daftar BVT; cek tenant existing/jaringan.")
    st.dataframe(
        blue_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Kategori BVT": st.column_config.TextColumn(width="medium"),
            "Tenant di SPBU Ini": st.column_config.TextColumn(width="medium"),
            "Contoh di SPBU Lain": st.column_config.TextColumn(width="large"),
            "Saran": st.column_config.TextColumn(width="large"),
        },
    )

    st.subheader("3. Hindari Red Ocean")
    st.caption("Kategori yang sudah ramai di sekitar SPBU. Jangan tambah brand sejenis kecuali punya konsep berbeda.")
    st.dataframe(
        red_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Kategori BVT": st.column_config.TextColumn(width="medium"),
            "Tenant di SPBU Ini": st.column_config.TextColumn(width="medium"),
            "Contoh di SPBU Lain": st.column_config.TextColumn(width="large"),
            "Saran": st.column_config.TextColumn(width="large"),
        },
    )

    st.download_button(
        "Unduh Excel rekomendasi SPBU ini",
        data=_excel_spbu(spbu, row, blue_df, red_df, ex),
        file_name=f"rekomendasi_nfr_{spbu}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="rekom_download_spbu",
    )

    st.divider()
    st.subheader("Rekomendasi seluruh SPBU Pertamina")
    st.caption(
        f"Ringkasan {format_angka(len(bvt))} SPBU: top 3 Blue/Red Ocean dan tenant aktif/berakhir. "
        "Untuk detail per SPBU, pilih SPBU di atas lalu unduh Excel-nya."
    )
    st.download_button(
        "Unduh rekomendasi semua SPBU (ringkasan)",
        data=_excel_semua(),
        file_name="rekomendasi_nfr_semua_spbu.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="rekom_download_semua",
    )
