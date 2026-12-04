"""Halaman Occupancy Rate: persentase lahan tersewa per SPBU."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import analytics as an
from src import charts
from src.data_loader import load_data_or_stop
from src.occupancy_data import load_occupancy_lahan
from src.config import KETERSEDIAAN_SNAPSHOT
from src.formatting import format_angka
from src.map_spbu import render_spbu_map
from src.occupancy_export import REGION_LABEL, build_occupancy_excel
from src.spbu_universe import brand_types, load_spbu_universe, spbu_ids_for_brands, universe_ringkasan

izin = load_data_or_stop()
lahan = an.prepare_lahan(load_occupancy_lahan(), izin)
occ_semua = an.occupancy_per_spbu(lahan)
universe_df = load_spbu_universe()
universe = universe_ringkasan(universe_df)

st.title("Occupancy Rate Lahan")
st.caption(
    "Persentase lahan tersewa per SPBU. Rumus: **lahan tersewa ÷ (tersewa + tersedia)**, "
    "dihitung per SPBU lalu diagregasi sesuai level wilayah."
)
st.caption(
    "**Sumber status:** **AgentLand** (database lahan backend terbaru) sebagai sumber "
    "utama; fallback baris `Tersewa` Master Lahan 09-November-2026 dan SPBU "
    "berstatus **Beroperasi** di Sewa Lahan & Izin Prinsip 03-December-2026. "
    "**Tersedia:** AgentLand + Master Lahan 03-December-2026. AgentLand memakai "
    "`LandCode` yang sama dengan `Kode Lahan`."
)

with st.expander("Filter wilayah & tampilan", expanded=True):
    f1, f2, f3 = st.columns(3)

    def _reset_provinsi() -> None:
        st.session_state.pop("occ_prov", None)
        st.session_state.pop("occ_kota", None)

    def _reset_kota() -> None:
        st.session_state.pop("occ_kota", None)

    region = f1.multiselect(
        "Region",
        sorted(occ_semua["Region"].dropna().unique()),
        key="occ_region",
        on_change=_reset_provinsi,
    )
    opsi_prov = sorted(
        occ_semua.loc[occ_semua["Region"].isin(region), "Provinsi"].dropna().unique()
    ) if region else sorted(occ_semua["Provinsi"].dropna().unique())
    provinsi = f2.multiselect(
        "Provinsi", opsi_prov, key="occ_prov", on_change=_reset_kota
    )
    dasar_kota = occ_semua
    if region:
        dasar_kota = dasar_kota[dasar_kota["Region"].isin(region)]
    if provinsi:
        dasar_kota = dasar_kota[dasar_kota["Provinsi"].isin(provinsi)]
    opsi_kota = sorted(dasar_kota["Kab./Kota"].dropna().unique())
    kota = f3.multiselect("Kab./Kota", opsi_kota, key="occ_kota")

    f4, f5 = st.columns([2, 1])
    level = f4.radio(
        "Agregasi tampilan",
        ["Region", "Provinsi", "Kab./Kota"],
        index=0,
        horizontal=True,
        key="occ_level",
    )
    min_total = f5.number_input(
        "Minimal total lahan per SPBU",
        min_value=1,
        max_value=50,
        value=5,
        step=1,
        help="Dipakai untuk grafik Top/Bottom SPBU agar SPBU dengan 1 lahan tidak mendominasi.",
        key="occ_min_total",
    )

    f6, f7, f8 = st.columns(3)
    status_level = f6.multiselect(
        "Status Level",
        sorted(occ_semua["Status Level"].dropna().unique()),
        key="occ_status_level",
    )
    tipe_spbu = f7.multiselect(
        "Tipe SPBU",
        sorted(occ_semua["Tipe SPBU"].dropna().unique()),
        key="occ_tipe_spbu",
    )
    brand = f8.multiselect(
        "Tipe Brand (tenant SPBU)",
        brand_types(),
        key="occ_brand",
        help="Memfilter SPBU yang memiliki tenant dengan tipe brand tersebut.",
    )

occ = occ_semua
if region:
    occ = occ[occ["Region"].isin(region)]
if provinsi:
    occ = occ[occ["Provinsi"].isin(provinsi)]
if kota:
    occ = occ[occ["Kab./Kota"].isin(kota)]
if status_level:
    occ = occ[occ["Status Level"].isin(status_level)]
if tipe_spbu:
    occ = occ[occ["Tipe SPBU"].isin(tipe_spbu)]
if brand:
    occ = occ[occ["No. SPBU"].isin(spbu_ids_for_brands(brand))]

if occ.empty:
    st.warning("Tidak ada SPBU yang cocok dengan filter wilayah.")
    st.stop()

tersewa = int(occ["Tersewa"].sum())
tersedia = int(occ["Tersedia"].sum())
total = tersewa + tersedia
occupancy = tersewa / total * 100 if total else 0
rata_rata = occ["Occupancy (%)"].mean()
penuh = int((occ["Occupancy (%)"] >= 99.999).sum())
rendah = int((occ["Occupancy (%)"] < 50).sum())

baris1 = st.columns(4)
baris1[0].metric("Occupancy Total", f"{format_angka(occupancy, 1)}%")
baris1[1].metric("Rata-rata per SPBU", f"{format_angka(rata_rata, 1)}%")
baris1[2].metric("SPBU dengan Lahan", format_angka(len(occ)))
baris1[3].metric("Total Lahan", format_angka(total))

baris2 = st.columns(4)
baris2[0].metric("Lahan Tersewa", format_angka(tersewa))
baris2[1].metric("Lahan Tersedia", format_angka(tersedia))
baris2[2].metric("SPBU Penuh (100%)", format_angka(penuh))
baris2[3].metric("SPBU < 50%", format_angka(rendah))

st.caption(
    "**Occupancy Total** = total tersewa ÷ total lahan (weighted, sama dengan angka region). "
    "**Rata-rata per SPBU** = rata-rata persentase tiap SPBU."
)
st.caption(
    f"dari **{format_angka(universe['total'])} total SPBU Pertamina** "
    f"({format_angka(universe['reguler'])} Reguler + "
    f"{format_angka(universe['existing_ekstra'])} existing); occupancy hanya untuk SPBU "
    "yang memiliki data lahan."
)

st.divider()

# --- Kelengkapan data lahan NFR ---------------------------------------------
univ = universe_df.copy()
if region:
    univ = univ[univ["Region"].isin(region)]
if provinsi:
    univ = univ[univ["Provinsi"].isin(provinsi)]
if kota:
    univ = univ[univ["Kota/Kabupaten"].isin(kota)]
if status_level:
    univ = univ[univ["Status Level"].isin(status_level)]
if tipe_spbu:
    univ = univ[univ["Tipe SPBU"].isin(tipe_spbu)]
if brand:
    univ = univ[univ["No. SPBU"].isin(spbu_ids_for_brands(brand))]

lahan_ids = set(lahan["No. SPBU"].dropna().astype(str))
univ["Sudah Lahan NFR"] = univ["No. SPBU"].astype(str).isin(lahan_ids)

total_univ = len(univ)
sudah_lahan = int(univ["Sudah Lahan NFR"].sum())
belum_lahan = total_univ - sudah_lahan
pct_sudah = sudah_lahan / total_univ * 100 if total_univ else 0

st.subheader("OR_SPBU — SPBU Memiliki NFR vs Belum")
st.caption(
    "**SPBU Memiliki NFR** = SPBU punya minimal satu baris lahan di "
    "**AgentLand**/`NFR Master Lahan` (Tersedia/Tersewa) **atau** berstatus "
    "**Beroperasi** di Sewa Lahan/Izin Prinsip 03-December-2026. "
    "**SPBU Belum Memiliki NFR** = tidak ada di sumber mana pun. "
    "Angka mengikuti filter di atas."
)

cakupan1, cakupan2, cakupan3 = st.columns(3)
cakupan1.metric("SPBU Memiliki NFR", format_angka(sudah_lahan))
cakupan2.metric("SPBU Belum Memiliki NFR", format_angka(belum_lahan))
cakupan3.metric("% SPBU Memiliki NFR", f"{format_angka(pct_sudah, 1)}%")
st.progress(min(max(pct_sudah / 100, 0.0), 1.0))

kiri, kanan = st.columns([1, 1])
with kiri:
    st.plotly_chart(
        charts.coverage_donut(sudah_lahan, belum_lahan),
        use_container_width=True,
        key="occ_coverage_donut",
    )
with kanan:
    cakupan_region = (
        univ.groupby("Region", dropna=False)
        .agg(
            **{
                "SPBU Memiliki NFR": ("Sudah Lahan NFR", "sum"),
                "Grand Total": ("No. SPBU", "nunique"),
            }
        )
        .reset_index()
    )
    cakupan_region["SPBU Belum Memiliki NFR"] = (
        cakupan_region["Grand Total"] - cakupan_region["SPBU Memiliki NFR"]
    )
    cakupan_region["% Memiliki NFR"] = (
        cakupan_region["SPBU Memiliki NFR"]
        / cakupan_region["Grand Total"]
        * 100
    ).round(1)
    cakupan_region = cakupan_region[
        [
            "Region",
            "SPBU Memiliki NFR",
            "SPBU Belum Memiliki NFR",
            "Grand Total",
            "% Memiliki NFR",
        ]
    ]
    cakupan_region["Region"] = (
        cakupan_region["Region"].map(REGION_LABEL).fillna(cakupan_region["Region"])
    )
    cakupan_region = cakupan_region.sort_values("Grand Total", ascending=False)
    total_row = pd.DataFrame(
        [
            {
                "Region": "Grand Total",
                "SPBU Memiliki NFR": sudah_lahan,
                "SPBU Belum Memiliki NFR": belum_lahan,
                "Grand Total": total_univ,
                "% Memiliki NFR": round(pct_sudah, 1),
            }
        ]
    )
    cakupan_region = pd.concat([cakupan_region, total_row], ignore_index=True)
    st.dataframe(
        cakupan_region,
        hide_index=True,
        use_container_width=True,
        height=300,
        column_config={
            "% Memiliki NFR": st.column_config.NumberColumn(
                "% Memiliki NFR", format="%.1f%%"
            ),
        },
    )

with st.expander(f"Daftar {format_angka(belum_lahan)} SPBU belum memiliki NFR"):
    belum_df = univ.loc[
        ~univ["Sudah Lahan NFR"],
        [
            "No. SPBU",
            "Nama SPBU",
            "Region",
            "Provinsi",
            "Kota/Kabupaten",
            "Status Level",
            "Tipe SPBU",
        ],
    ].sort_values(["Region", "Provinsi", "No. SPBU"])
    st.dataframe(belum_df, hide_index=True, use_container_width=True, height=320)
    st.download_button(
        "Unduh daftar SPBU belum ada lahan NFR (CSV)",
        data=belum_df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"spbu_belum_ada_lahan_nfr_{KETERSEDIAAN_SNAPSHOT}.csv",
        mime="text/csv",
        use_container_width=True,
        key="unduh_belum_lahan",
    )

st.divider()

st.subheader("Peta Occupancy per SPBU")
st.caption("Warna titik = Tipe SPBU; ukuran/zoom mengikuti filter.")
render_spbu_map(occ, color_col="Tipe SPBU", region_col="Region", height=480)

st.divider()

kiri, kanan = st.columns([1, 1])
with kiri:
    st.subheader("Occupancy Keseluruhan")
    st.plotly_chart(
        charts.occupancy_gauge(occupancy),
        use_container_width=True,
        key="occ_gauge",
    )
with kanan:
    st.subheader("Sebaran SPBU")
    st.plotly_chart(
        charts.occupancy_status_donut(an.occupancy_status(occ)),
        use_container_width=True,
        key="occ_status_donut",
    )

data_level = an.occupancy_by(occ, level)
data_chart = data_level.nlargest(30, "Total Lahan") if len(data_level) > 30 else data_level
if len(data_level) > 30:
    st.caption(f"Menampilkan 30 dari {len(data_level)} {level.lower()} dengan total lahan terbanyak.")

kiri, kanan = st.columns(2)
with kiri:
    st.subheader(f"Occupancy per {level}")
    st.plotly_chart(
        charts.occupancy_bar(data_chart, level),
        use_container_width=True,
        key="occ_bar_level",
    )
with kanan:
    st.subheader("Distribusi Occupancy per Wilayah")
    heat_data = an.occupancy_heatmap(occ, level)
    heat_data = heat_data.loc[heat_data.sum(axis=1).nlargest(20).index]
    st.plotly_chart(
        charts.occupancy_heatmap(heat_data),
        use_container_width=True,
        key="occ_heatmap",
    )

st.subheader("Total Lahan vs Occupancy per SPBU")
st.plotly_chart(
    charts.occupancy_scatter(occ),
    use_container_width=True,
    key="occ_scatter",
)

sub = occ[occ["Total Lahan"] >= min_total]
kiri, kanan = st.columns(2)
with kiri:
    st.subheader("10 SPBU Occupancy Tertinggi")
    if sub.empty:
        st.info("Tidak ada SPBU dengan total lahan memenuhi ambang minimum.")
    else:
        st.plotly_chart(
            charts.occupancy_top_bar(an.occupancy_top(sub, 10, terendah=False)),
            use_container_width=True,
            key="occ_top_tertinggi",
        )
with kanan:
    st.subheader("10 SPBU Occupancy Terendah")
    if sub.empty:
        st.info("Tidak ada SPBU dengan total lahan memenuhi ambang minimum.")
    else:
        st.plotly_chart(
            charts.occupancy_top_bar(an.occupancy_top(sub, 10, terendah=True)),
            use_container_width=True,
            key="occ_top_terendah",
        )

st.divider()

st.subheader("Detail Occupancy per SPBU")
kolom = ["No. SPBU", "Region", "Provinsi", "Kab./Kota", "Tersewa", "Tersedia", "Total Lahan", "Occupancy (%)"]
tabel = occ.loc[:, kolom].sort_values("Occupancy (%)", ascending=False)
st.dataframe(
    tabel,
    hide_index=True,
    use_container_width=True,
    height=420,
    column_config={
        "Occupancy (%)": st.column_config.NumberColumn("Occupancy (%)", format="%.1f%%"),
    },
)
st.download_button(
    "Unduh Excel Occupancy per SPBU (Data + OR_Lahan)",
    data=build_occupancy_excel(),
    file_name=f"nfr_occupancy_per_spbu_{KETERSEDIAAN_SNAPSHOT}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True,
    key="unduh_occ",
)
st.caption(
    "File Excel berisi **seluruh SPBU Reguler** dengan lahan Tersedia/Tersewa "
    "(sheet `Data` + pivot `OR_Lahan`), tidak mengikuti filter tampilan di atas."
)

with st.expander("Cara menghitung", expanded=False):
    st.markdown(
        """
        - **Per SPBU:** `Occupancy = lahan tersewa ÷ (lahan tersewa + lahan tersedia)`.
          Hanya lahan dengan `Status Sewa` Tersewa/Tersedia yang dihitung; baris
          berstatus lain tidak masuk penyebut.
        - **Agregasi wilayah:** total tersewa dibagi total lahan di wilayah tersebut
          (weighted). Ini sama dengan menjumlahkan pembilang dan penyebut seluruh
          SPBU, bukan merata-ratakan persentase.
        - **Rata-rata per SPBU** ditampilkan terpisah agar terlihat perbedaan antara
          perspektif lahan dan perspektif jumlah outlet.
        - **OR_SPBU** menghitung SPBU yang punya minimal satu baris di
          **AgentLand**/`NFR Master Lahan` atau berstatus **Beroperasi** di Sewa
          Lahan/Izin Prinsip 03-December-2026. SPBU dengan lahan tetapi occupancy
          0% tetap dihitung **memiliki NFR**; yang belum memiliki NFR adalah SPBU
          tanpa data lahan maupun tenant aktif.
        - **Sumber utama:** `AgentLand.xls` (database backend, satu baris terbaru
          per `LandCode`). Status `Tersewa`/`Tersedia` diambil dari
          `StatusRental`. Fallback: Master Lahan Desember + Tersewa November.
        - **SPBU aktif tanpa baris Tersewa:** jika ada SPBU `Beroperasi` di
          Sewa/Izin tetapi belum punya baris `Tersewa`, ditambahkan minimal satu
          lahan aktif (`AKTIF-<No SPBU>`). Saat ini hanya 2 SPBU.
        - Default tampilan adalah **Region**; ubah radio untuk melihat Provinsi atau
          Kab./Kota.
        """
    )
