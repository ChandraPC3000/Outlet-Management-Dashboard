"""Halaman Benchmark Harga Sewa Lahan NFR per m² per bulan."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.benchmark_harga import (
    ANOMALI_LABELS,
    KATEGORI_LUAS_LABELS,
    benchmark_acuan,
    kategori_luas,
    kategori_rasio,
    load_benchmark_data,
    ringkasan_benchmark,
    tabel_benchmark,
)
from src.charts import PALETTE_GELAP
from src.config import PALETTE
from src.excel_export import build_excel, build_workbook
from src.formatting import format_angka, format_rupiah


def _gelap() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


GELAP = _gelap()
PALET = PALETTE_GELAP if GELAP else PALETTE
TEMPLATE = "plotly_dark" if GELAP else "plotly_white"
FONT = "#e5e7eb" if GELAP else "#111827"
GRID = "#374151" if GELAP else "#e5e7eb"
WARNA_ANOMALI = {
    ANOMALI_LABELS[0]: PALET[1],
    ANOMALI_LABELS[1]: PALET[2],
    ANOMALI_LABELS[2]: PALET[3],
    ANOMALI_LABELS[3]: PALET[4],
}


def _gaya(fig: go.Figure, height: int = 360, legend: bool = False) -> go.Figure:
    fig.update_layout(
        template=TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=FONT, size=12),
        margin=dict(l=10, r=10, t=30, b=10),
        height=height,
        showlegend=legend,
    )
    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID)
    return fig


def _rp(value: float) -> str:
    return format_rupiah(value, singkat=False)


def _rp_ringkas(value: float) -> str:
    """Format pendek untuk label grafik: Rp 232 rb / Rp 1,2 jt."""
    if value >= 1_000_000_000:
        return f"Rp {format_angka(value / 1_000_000_000, 1)} M"
    if value >= 1_000_000:
        return f"Rp {format_angka(value / 1_000_000, 1)} jt"
    if value >= 1_000:
        return f"Rp {format_angka(value / 1_000, 0)} rb"
    return f"Rp {format_angka(value, 0)}"


def _excel_benchmark(data: pd.DataFrame, ringkasan: dict, dimensi: str) -> bytes:
    ringkasan_df = pd.DataFrame(
        [
            ("Lahan valid (Tersewa, harga > 0, luas > 0, durasi valid)", ringkasan["lahan"]),
            ("Jumlah SPBU", ringkasan["spbu"]),
            ("Median Rp/m²/bulan", round(ringkasan["median"], 2)),
            ("Rata-rata Rp/m²/bulan", round(ringkasan["mean"], 2)),
            ("P25 Rp/m²/bulan", round(ringkasan["p25"], 2)),
            ("P75 Rp/m²/bulan", round(ringkasan["p75"], 2)),
            ("Total nilai sewa kontrak (Rp)", ringkasan["total_sewa"]),
            ("Median luas (m²)", round(ringkasan["median_luas"], 2)),
            ("Median durasi kontrak (bulan)", round(ringkasan["median_durasi"], 2)),
            ("Lahan juga ada di Web Kemitraan (harga > 0)", ringkasan["ada_di_web"]),
            ("Harga cocok dengan Web Kemitraan", ringkasan["web_cocok"]),
        ],
        columns=["Metrik", "Nilai"],
    )
    benchmark_df = tabel_benchmark(data, dimensi)
    anomali_df = data[
        data["Kategori Anomali"].astype(str).isin([ANOMALI_LABELS[0], ANOMALI_LABELS[2], ANOMALI_LABELS[3]])
    ].sort_values("Rasio vs Benchmark", ascending=False)
    kolom = [
        "No. SPBU",
        "Kode Lahan",
        "Region",
        "Provinsi",
        "Kota/Kab",
        "Tenant",
        "Luas (M2)",
        "Harga Sewa (Rp)",
        "Tanggal Mulai Sewa",
        "Tanggal Berakhir Sewa",
        "Durasi (bulan)",
        "Harga per m² per bulan",
        "Benchmark (Rp/m²/bln)",
        "Rasio vs Benchmark",
        "Gap vs Benchmark (%)",
        "Kategori Anomali",
        "Sumber Benchmark",
        "Harga Web Kemitraan (Rp)",
        "Road Type",
        "SES",
    ]
    detail = data.loc[:, [c for c in kolom if c in data.columns]].copy()
    return build_workbook(
        {
            "Ringkasan": ringkasan_df,
            "Benchmark": benchmark_df,
            "Anomali": anomali_df,
            "Data": detail,
        }
    )


df = load_benchmark_data()

st.title("Benchmark Harga Sewa Lahan")
st.caption(
    "Benchmark **Rp/m²/bulan** dari kontrak lahan NFR berstatus `Tersewa` "
    "(Master Lahan NFR + atribut Web Kemitraan). "
    "Rumus: **Harga Sewa (Rp) ÷ Luas (m²) ÷ Durasi kontrak (bulan)**. "
    "Harga Sewa di Master Lahan/Web Kemitraan adalah **nilai kontrak total**, "
    "bukan harga per tahun."
)

# --- Filter ------------------------------------------------------------------
with st.expander("Filter data benchmark", expanded=True):
    f1, f2, f3, f4 = st.columns(4)

    def _reset_prov() -> None:
        st.session_state.pop("bench_prov", None)
        st.session_state.pop("bench_kota", None)

    def _reset_kota() -> None:
        st.session_state.pop("bench_kota", None)

    region = f1.multiselect(
        "Region",
        sorted(df["Region"].dropna().unique()),
        key="bench_region",
        on_change=_reset_prov,
    )
    opsi_prov = (
        sorted(df.loc[df["Region"].isin(region), "Provinsi"].dropna().unique())
        if region
        else sorted(df["Provinsi"].dropna().unique())
    )
    provinsi = f2.multiselect(
        "Provinsi", opsi_prov, key="bench_prov", on_change=_reset_kota
    )
    dasar_kota = df
    if region:
        dasar_kota = dasar_kota[dasar_kota["Region"].isin(region)]
    if provinsi:
        dasar_kota = dasar_kota[dasar_kota["Provinsi"].isin(provinsi)]
    kota = f3.multiselect(
        "Kota/Kab", sorted(dasar_kota["Kota/Kab"].dropna().unique()), key="bench_kota"
    )
    tipe_spbu = f4.multiselect(
        "Tipe SPBU", sorted(df["Tipe SPBU"].dropna().unique()), key="bench_tipe"
    )

    f5, f6, f7 = st.columns(3)
    kat_luas = f5.multiselect("Kategori Luas", KATEGORI_LUAS_LABELS, key="bench_kat")
    road = f6.multiselect(
        "Road Type", sorted(df["Road Type"].dropna().unique()), key="bench_road"
    )
    ses = f7.multiselect("SES", sorted(df["SES"].dropna().unique()), key="bench_ses")

    if st.button("Reset filter", key="bench_reset"):
        for key in (
            "bench_region",
            "bench_prov",
            "bench_kota",
            "bench_tipe",
            "bench_kat",
            "bench_road",
            "bench_ses",
            "bench_cari",
            "bench_anomali",
        ):
            st.session_state.pop(key, None)
        st.rerun()

f = df.copy()
if region:
    f = f[f["Region"].isin(region)]
if provinsi:
    f = f[f["Provinsi"].isin(provinsi)]
if kota:
    f = f[f["Kota/Kab"].isin(kota)]
if tipe_spbu:
    f = f[f["Tipe SPBU"].isin(tipe_spbu)]
if kat_luas:
    f = f[f["Kategori Luas"].astype(str).isin(kat_luas)]
if road:
    f = f[f["Road Type"].isin(road)]
if ses:
    f = f[f["SES"].isin(ses)]

if f.empty:
    st.warning("Tidak ada lahan yang cocok dengan filter benchmark.")
    st.stop()

info = ringkasan_benchmark(f)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Lahan Valid", format_angka(info["lahan"]))
k2.metric("SPBU", format_angka(info["spbu"]))
k3.metric("Median Rp/m²/bln", _rp(info["median"]))
k4.metric("Rata-rata Rp/m²/bln", _rp(info["mean"]))
st.caption(
    f"Rentang antar-kuartil (P25–P75): **{_rp(info['p25'])} – {_rp(info['p75'])}** · "
    f"Total nilai sewa kontrak: **{format_rupiah(info['total_sewa'])}** · "
    f"Median luas: **{format_angka(info['median_luas'], 1)} m²** · "
    f"Median durasi kontrak: **{format_angka(info['median_durasi'], 1)} bulan**."
)

tab_benchmark, tab_anomali, tab_kalkulator, tab_detail = st.tabs(
    ["Ringkasan & Benchmark", "Deteksi Anomali", "Kalkulator", "Detail Lahan"]
)

# =============================================================== TAB BENCHMARK
with tab_benchmark:
    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Distribusi Harga per m² per Bulan")
        p99 = float(f["Harga per m² per bulan"].quantile(0.99))
        tampil = f[f["Harga per m² per bulan"] <= p99]
        jumlah_di_atas = int((f["Harga per m² per bulan"] > p99).sum())
        fig = px.histogram(
            tampil,
            x="Harga per m² per bulan",
            nbins=45,
            color_discrete_sequence=[PALET[1]],
            labels={"Harga per m² per bulan": "Rp/m²/bulan", "count": "Jumlah lahan"},
        )
        fig.add_vline(
            x=info["median"],
            line_dash="dash",
            line_color=PALET[4],
            annotation_text=f"Median {_rp(info['median'])}",
            annotation_position="top right",
        )
        fig.update_layout(bargap=0.05, yaxis_title="Jumlah lahan")
        fig.update_xaxes(tickprefix="Rp ", tickformat="~s", nticks=4, tickangle=0)
        st.plotly_chart(_gaya(fig, 370), use_container_width=True)
        st.caption(
            f"Outlier di atas P99 ({_rp(p99)}) tidak ditampilkan: "
            f"**{format_angka(jumlah_di_atas)} lahan**."
        )

    with kanan:
        st.subheader("Sebaran per Region")
        box_df = f[f["Region"].ne("Tidak diketahui")]
        urut = (
            box_df.groupby("Region")["Harga per m² per bulan"]
            .median()
            .sort_values()
            .index.tolist()
        )
        fig = px.box(
            box_df,
            x="Harga per m² per bulan",
            y="Region",
            color="Region",
            orientation="h",
            color_discrete_sequence=PALET,
            labels={"Harga per m² per bulan": "Rp/m²/bulan (skala log)", "Region": ""},
        )
        tickvals = [1e5, 1e7]
        ticktext = ["100 rb", "10 jt"]
        fig.update_xaxes(
            type="log",
            tickvals=tickvals,
            ticktext=ticktext,
            tickfont=dict(size=10),
            tickangle=0,
            range=[3.8, 8.3],
            title=None,
        )
        fig.update_yaxes(categoryorder="array", categoryarray=urut)
        fig.update_layout(showlegend=False)
        st.plotly_chart(_gaya(fig, 370), use_container_width=True)
        st.caption("Garis tengah kotak = median; skala log agar rentang lebar terbaca.")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Median Rp/m²/bln per Region")
        reg = tabel_benchmark(f[f["Region"].ne("Tidak diketahui")], "Region").sort_values(
            "Median (Rp/m²/bln)"
        )
        reg["Label"] = [_rp_ringkas(v) for v in reg["Median (Rp/m²/bln)"]]
        fig = px.bar(
            reg,
            x="Median (Rp/m²/bln)",
            y="Region",
            orientation="h",
            text="Label",
            color_discrete_sequence=[PALET[1]],
            hover_data={"Jumlah Lahan": True, "Median (Rp/m²/bln)": ":,.0f"},
            labels={"Median (Rp/m²/bln)": "Median Rp/m²/bln", "Region": ""},
        )
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=10)
        fig.update_xaxes(
            showticklabels=False,
            range=[0, float(reg["Median (Rp/m²/bln)"].max()) * 2.1],
            title=None,
        )
        st.plotly_chart(_gaya(fig, 370), use_container_width=True)

    with kanan:
        st.subheader("Median Rp/m²/bln per Kategori Luas")
        kat = tabel_benchmark(f, "Kategori Luas")
        kat["Kategori Luas"] = pd.Categorical(
            kat["Kategori Luas"].astype(str),
            categories=KATEGORI_LUAS_LABELS,
            ordered=True,
        )
        kat = kat.sort_values("Kategori Luas")
        kat["Label"] = [_rp_ringkas(v) for v in kat["Median (Rp/m²/bln)"]]
        fig = px.bar(
            kat,
            x="Median (Rp/m²/bln)",
            y="Kategori Luas",
            orientation="h",
            text="Label",
            color_discrete_sequence=[PALET[2]],
            hover_data={"Jumlah Lahan": True, "Median (Rp/m²/bln)": ":,.0f"},
            labels={"Kategori Luas": "", "Median (Rp/m²/bln)": "Median Rp/m²/bln"},
        )
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=10)
        fig.update_xaxes(
            showticklabels=False,
            range=[0, float(kat["Median (Rp/m²/bln)"].max()) * 2.1],
            title=None,
        )
        fig.update_yaxes(categoryorder="array", categoryarray=list(KATEGORI_LUAS_LABELS))
        st.plotly_chart(_gaya(fig, 370), use_container_width=True)
        st.caption("Makin kecil luas lahan, makin tinggi harga per m² — benchmark wajib sekategori luas.")

    st.divider()
    st.subheader("Tabel Benchmark")
    c1, c2 = st.columns([2, 1])
    dimensi = c1.selectbox(
        "Dimensi benchmark",
        ["Region", "Provinsi", "Kota/Kab", "Kategori Luas", "Tipe SPBU", "Road Type", "SES"],
        index=0,
        key="bench_dimensi",
    )
    tabel = tabel_benchmark(f, dimensi).sort_values("Median (Rp/m²/bln)", ascending=False)
    c2.download_button(
        "Unduh Excel benchmark (hasil filter)",
        data=_excel_benchmark(f, info, dimensi),
        file_name="benchmark_harga_sewa_lahan.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="bench_download",
        use_container_width=True,
    )
    st.dataframe(
        tabel,
        use_container_width=True,
        hide_index=True,
        height=380,
        column_config={
            "Jumlah Lahan": st.column_config.NumberColumn(format="%d"),
            "Median (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Rata-rata (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "P25 (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "P75 (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Min (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Max (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Total Nilai Sewa (Rp)": st.column_config.NumberColumn(format="%.0f"),
        },
    )
    st.caption(
        "**Median** dipakai sebagai benchmark utama karena tahan outlier; "
        "rata-rata ikut ditampilkan sebagai pembanding. "
        "Benchmark per baris dihitung dari median **Region × Kategori Luas** "
        "bila minimal 20 sampel, fallback median Region, lalu median nasional."
    )

# =============================================================== TAB ANOMALI
with tab_anomali:
    hitung = f["Kategori Anomali"].astype(str).value_counts()
    n_rendah = int(hitung.get(ANOMALI_LABELS[0], 0))
    n_wajar = int(hitung.get(ANOMALI_LABELS[1], 0))
    n_tinggi = int(hitung.get(ANOMALI_LABELS[2], 0))
    n_ekstrem = int(hitung.get(ANOMALI_LABELS[3], 0))
    n_anomali = n_rendah + n_tinggi + n_ekstrem
    tinggi_df = f[f["Kategori Anomali"].astype(str).isin([ANOMALI_LABELS[2], ANOMALI_LABELS[3]])].copy()
    tinggi_df["Selisih Indikatif (Rp)"] = (
        tinggi_df["Harga Sewa (Rp)"]
        - tinggi_df["Benchmark (Rp/m²/bln)"]
        * tinggi_df["Luas (M2)"]
        * tinggi_df["Durasi (bulan)"]
    ).clip(lower=0)

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Tinggi (≥2×)", format_angka(n_tinggi + n_ekstrem))
    a2.metric("Rendah (<0,5×)", format_angka(n_rendah))
    a3.metric("% di Luar Wajar", f"{n_anomali / len(f) * 100:.1f}%")
    a4.metric("Selisih Indikatif", format_rupiah(float(tinggi_df["Selisih Indikatif (Rp)"].sum())))
    st.caption(
        "Kategori dihitung dari **Rasio = Harga per m²/bln ÷ Benchmark** "
        "(benchmark Region × Kategori Luas, min. 20 sampel). "
        "Rendah: <0,5× · Wajar: 0,5–2× · Tinggi: 2–5× · Ekstrem: ≥5×. "
        "Selisih indikatif = kelebihan nilai kontrak di atas benchmark untuk anomali tinggi/ekstrem."
    )

    kiri, kanan = st.columns([2, 3])
    with kiri:
        st.subheader("Jumlah Lahan per Kategori")
        kat_df = (
            pd.DataFrame({"Kategori": ANOMALI_LABELS})
            .assign(Jumlah=lambda d: d["Kategori"].map(hitung).fillna(0).astype(int))
        )
        fig = px.bar(
            kat_df,
            x="Jumlah",
            y="Kategori",
            orientation="h",
            text="Jumlah",
            color="Kategori",
            color_discrete_map=WARNA_ANOMALI,
            labels={"Jumlah": "", "Kategori": ""},
        )
        fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_xaxes(range=[0, max(1, int(kat_df["Jumlah"].max())) * 1.5])
        fig.update_layout(showlegend=False)
        st.plotly_chart(_gaya(fig, 360), use_container_width=True)

    with kanan:
        st.subheader("Harga vs Benchmark per Lahan")
        fig = px.scatter(
            f,
            x="Benchmark (Rp/m²/bln)",
            y="Harga per m² per bulan",
            color="Kategori Anomali",
            color_discrete_map=WARNA_ANOMALI,
            hover_data={
                "Kode Lahan": True,
                "Region": True,
                "Luas (M2)": ":.1f",
                "Harga Sewa (Rp)": ":,.0f",
                "Rasio vs Benchmark": ":.2f",
                "Harga per m² per bulan": ":,.0f",
                "Benchmark (Rp/m²/bln)": ":,.0f",
            },
            labels={
                "Benchmark (Rp/m²/bln)": "Benchmark",
                "Harga per m² per bulan": "Harga lahan",
                "Kategori Anomali": "",
            },
            render_mode="webgl",
            opacity=0.65,
        )
        lo = max(1.0, float(min(f["Benchmark (Rp/m²/bln)"].min(), f["Harga per m² per bulan"].min())))
        hi = float(max(f["Benchmark (Rp/m²/bln)"].max(), f["Harga per m² per bulan"].max()))
        fig.add_trace(
            go.Scatter(
                x=[lo, hi],
                y=[lo, hi],
                mode="lines",
                line=dict(color=FONT, dash="dash", width=1),
                name="Harga = Benchmark",
                hoverinfo="skip",
            )
        )
        tickvals = [1e4, 1e5, 1e6, 1e7, 1e8, 1e9]
        ticktext = ["Rp 10 rb", "Rp 100 rb", "Rp 1 jt", "Rp 10 jt", "Rp 100 jt", "Rp 1 M"]
        fig.update_xaxes(
            type="log", tickvals=tickvals, ticktext=ticktext, tickangle=0, range=[3.5, 8.8]
        )
        fig.update_yaxes(
            type="log", tickvals=tickvals, ticktext=ticktext, tickangle=0, range=[3.5, 8.8]
        )
        fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
        st.plotly_chart(_gaya(fig, 360, legend=True), use_container_width=True)
        st.caption("Titik di atas garis putus-putus = harga di atas benchmark; sumbu log dalam Rp/m²/bln.")

    st.divider()
    st.subheader("Daftar Anomali")
    pilih = st.selectbox(
        "Tampilkan",
        [
            "Anomali tinggi & ekstrem (≥2×)",
            "Anomali rendah (<0,5×)",
            "Semua anomali (di luar 0,5–2×)",
            "Semua lahan",
        ],
        key="bench_anomali_pilih",
    )
    if pilih.startswith("Anomali tinggi"):
        daftar = f[f["Kategori Anomali"].astype(str).isin([ANOMALI_LABELS[2], ANOMALI_LABELS[3]])]
    elif pilih.startswith("Anomali rendah"):
        daftar = f[f["Kategori Anomali"].astype(str).eq(ANOMALI_LABELS[0])]
    elif pilih.startswith("Semua anomali"):
        daftar = f[~f["Kategori Anomali"].astype(str).eq(ANOMALI_LABELS[1])]
    else:
        daftar = f
    daftar = daftar.sort_values("Rasio vs Benchmark", ascending=False).copy()
    kolom_anomali = [
        "Kode Lahan",
        "No. SPBU",
        "Region",
        "Provinsi",
        "Kota/Kab",
        "Tenant",
        "Luas (M2)",
        "Harga Sewa (Rp)",
        "Durasi (bulan)",
        "Harga per m² per bulan",
        "Benchmark (Rp/m²/bln)",
        "Rasio vs Benchmark",
        "Gap vs Benchmark (%)",
        "Kategori Anomali",
        "Sumber Benchmark",
    ]
    tampil_anomali = daftar.loc[:, [c for c in kolom_anomali if c in daftar.columns]].rename(
        columns={
            "Luas (M2)": "Luas (m²)",
            "Durasi (bulan)": "Durasi (bln)",
            "Harga per m² per bulan": "Harga (Rp/m²/bln)",
            "Benchmark (Rp/m²/bln)": "Benchmark (Rp/m²/bln)",
            "Rasio vs Benchmark": "Rasio",
            "Gap vs Benchmark (%)": "Gap (%)",
        }
    )
    st.caption(f"Menampilkan **{format_angka(len(tampil_anomali))}** lahan.")
    st.dataframe(
        tampil_anomali,
        use_container_width=True,
        hide_index=True,
        height=420,
        column_config={
            "Luas (m²)": st.column_config.NumberColumn(format="%.2f"),
            "Harga Sewa (Rp)": st.column_config.NumberColumn(format="%.0f"),
            "Durasi (bln)": st.column_config.NumberColumn(format="%.1f"),
            "Harga (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Benchmark (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Rasio": st.column_config.NumberColumn(format="%.2f"),
            "Gap (%)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    st.download_button(
        "Unduh daftar anomali (Excel)",
        data=build_excel(tampil_anomali, "Anomali"),
        file_name="anomali_harga_sewa_lahan.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="bench_download_anomali",
    )

# =============================================================== TAB KALKULATOR
with tab_kalkulator:
    st.subheader("Kalkulator Harga Sewa vs Benchmark")
    st.caption(
        "Masukkan luas lahan dan harga sewa untuk melihat harga per m² per bulan, "
        "lalu bandingkan dengan benchmark internal NFR atau benchmark manual "
        "(mis. Rp 20.833/m²/bln dari *Rental Price of Shophouse*)."
    )
    kiri, kanan = st.columns([2, 3])
    with kiri:
        calc_luas = st.number_input(
            "Luas lahan (m²)",
            min_value=0.01,
            max_value=2_000_000.0,
            value=8.0,
            step=0.5,
            format="%.2f",
            key="bench_calc_luas",
        )
        calc_harga = st.number_input(
            "Harga sewa (Rp)",
            min_value=0.0,
            max_value=1_000_000_000_000.0,
            value=5_000_000.0,
            step=500_000.0,
            format="%.0f",
            key="bench_calc_harga",
        )
        calc_periode = st.radio(
            "Periode harga sewa",
            ["Per tahun", "Per bulan"],
            horizontal=True,
            key="bench_calc_periode",
        )
        calc_mode = st.selectbox(
            "Acuan benchmark",
            [
                "Median NFR — Region + kategori luas",
                "Median NFR — Nasional + kategori luas",
                "Manual / benchmark eksternal",
            ],
            key="bench_calc_mode",
        )
        calc_region = "Nasional"
        calc_manual = 20_833.0
        if calc_mode.startswith("Median NFR — Region"):
            opsi_region = ["Nasional"] + sorted(f["Region"].dropna().unique())
            default_idx = opsi_region.index("JTM BALINUS") if "JTM BALINUS" in opsi_region else 0
            calc_region = st.selectbox(
                "Region acuan", opsi_region, index=default_idx, key="bench_calc_region"
            )
        elif calc_mode.startswith("Manual"):
            calc_manual = st.number_input(
                "Benchmark manual (Rp/m²/bln)",
                min_value=0.0,
                max_value=1_000_000_000.0,
                value=20_833.0,
                step=1_000.0,
                format="%.0f",
                key="bench_calc_manual",
            )
            st.caption("Contoh: Rp 20.833/m²/bln = benchmark *Rental Price of Shophouse*.")

    with kanan:
        bulan = 12.0 if calc_periode == "Per tahun" else 1.0
        per_m2_bln = calc_harga / calc_luas / bulan if calc_luas > 0 else 0.0
        per_m2_thn = per_m2_bln * 12
        if calc_mode.startswith("Manual"):
            bench, n_sampel, sumber = float(calc_manual), 0, "Manual"
        elif calc_mode.startswith("Median NFR — Nasional"):
            bench, n_sampel, sumber = benchmark_acuan(f, calc_luas, None)
        else:
            bench, n_sampel, sumber = benchmark_acuan(
                f, calc_luas, None if calc_region == "Nasional" else calc_region
            )
        rasio = per_m2_bln / bench if bench > 0 else np.nan
        gap_pct = (rasio - 1) * 100 if pd.notna(rasio) else np.nan
        kat = kategori_rasio(rasio) if pd.notna(rasio) else "-"

        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m1.metric("Harga Anda", f"{_rp(per_m2_bln)}/m²/bln")
        m2.metric("Benchmark", f"{_rp(bench)}/m²/bln")
        m3.metric("Gap", f"{gap_pct:+.1f}%" if pd.notna(gap_pct) else "-")
        m4.metric("Kategori", kat)
        st.caption(
            f"Benchmark: **{sumber}**"
            + (f" · {format_angka(n_sampel)} sampel" if n_sampel else "")
            + f" · Setara **{_rp(per_m2_thn)}/m²/tahun**."
        )

        banding = pd.DataFrame(
            {
                "Komponen": ["Harga Anda", "Benchmark"],
                "Rp/m²/bln": [per_m2_bln, bench],
                "Label": [_rp_ringkas(per_m2_bln), _rp_ringkas(bench)],
            }
        )
        fig = px.bar(
            banding,
            x="Rp/m²/bln",
            y="Komponen",
            orientation="h",
            text="Label",
            color="Komponen",
            color_discrete_map={"Harga Anda": PALET[1], "Benchmark": PALET[3]},
        )
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=10)
        fig.update_xaxes(
            tickprefix="Rp ",
            tickformat="~s",
            nticks=3,
            tickangle=0,
            range=[0, max(per_m2_bln, bench, 1) * 2.1],
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(_gaya(fig, 230), use_container_width=True)

        if pd.notna(rasio):
            if rasio >= 2:
                pesan = f"Harga ini **{format_angka(rasio, 2)}× benchmark** (di atas benchmark)."
            elif rasio < 0.5:
                pesan = f"Harga ini hanya **{format_angka(rasio, 2)}× benchmark** (di bawah benchmark)."
            else:
                pesan = f"Harga ini **{format_angka(rasio, 2)}× benchmark** (dalam rentang wajar 0,5–2×)."
            st.markdown(pesan)

# =============================================================== TAB DETAIL
with tab_detail:
    st.subheader("Detail Lahan")
    d1, d2 = st.columns([3, 2])
    cari = d1.text_input(
        "Cari Kode Lahan / No SPBU / Tenant / Wilayah",
        placeholder="contoh: 5464419-IN-001 atau Enduro",
        key="bench_cari",
    )
    pilih_anomali = d2.multiselect(
        "Kategori Anomali", ANOMALI_LABELS, key="bench_anomali"
    )

    detail = f.copy()
    if cari:
        mask = detail[
            ["Kode Lahan", "No. SPBU", "Tenant", "Region", "Provinsi", "Kota/Kab"]
        ].apply(lambda s: s.astype("string").str.contains(cari, case=False, na=False)).any(axis=1)
        detail = detail[mask]
    if pilih_anomali:
        detail = detail[detail["Kategori Anomali"].astype(str).isin(pilih_anomali)]
    detail = detail.sort_values("Harga per m² per bulan", ascending=False)

    kolom_detail = [
        "Kode Lahan",
        "No. SPBU",
        "Region",
        "Provinsi",
        "Kota/Kab",
        "Tenant",
        "Luas (M2)",
        "Harga Sewa (Rp)",
        "Durasi (bulan)",
        "Harga per m² per bulan",
        "Benchmark (Rp/m²/bln)",
        "Rasio vs Benchmark",
        "Gap vs Benchmark (%)",
        "Kategori Anomali",
        "Road Type",
        "SES",
    ]
    tabel_detail = detail.loc[:, [c for c in kolom_detail if c in detail.columns]].rename(
        columns={
            "Luas (M2)": "Luas (m²)",
            "Durasi (bulan)": "Durasi (bln)",
            "Harga per m² per bulan": "Harga (Rp/m²/bln)",
            "Benchmark (Rp/m²/bln)": "Benchmark (Rp/m²/bln)",
            "Rasio vs Benchmark": "Rasio",
            "Gap vs Benchmark (%)": "Gap (%)",
        }
    )
    st.caption(
        f"Menampilkan **{format_angka(len(tabel_detail))}** dari **{format_angka(len(f))}** lahan hasil filter."
    )
    st.dataframe(
        tabel_detail,
        use_container_width=True,
        hide_index=True,
        height=460,
        column_config={
            "Luas (m²)": st.column_config.NumberColumn(format="%.2f"),
            "Harga Sewa (Rp)": st.column_config.NumberColumn(format="%.0f"),
            "Durasi (bln)": st.column_config.NumberColumn(format="%.1f"),
            "Harga (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Benchmark (Rp/m²/bln)": st.column_config.NumberColumn(format="%.0f"),
            "Rasio": st.column_config.NumberColumn(format="%.2f"),
            "Gap (%)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    st.download_button(
        "Unduh detail lahan (Excel)",
        data=build_excel(tabel_detail, "Detail"),
        file_name="detail_harga_sewa_lahan.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="bench_download_detail",
    )

    st.divider()
    with st.expander("Konsistensi harga Master Lahan vs Web Kemitraan", expanded=False):
        web_valid = f[f["Harga Web Kemitraan (Rp)"] > 0]
        cocok = web_valid[web_valid["Harga Web Kemitraan (Rp)"].eq(web_valid["Harga Sewa (Rp)"])]
        st.markdown(
            f"- Lahan benchmark yang juga ada di Web Kemitraan dengan harga > 0: "
            f"**{format_angka(len(web_valid))}** dari **{format_angka(len(f))}** lahan "
            f"({len(web_valid) / len(f) * 100:.1f}%).\n"
            f"- Harga Master Lahan **sama** dengan harga Web Kemitraan pada "
            f"**{format_angka(len(cocok))}** lahan "
            f"({(len(cocok) / len(web_valid) * 100) if len(web_valid) else 0:.1f}% dari yang cocok).\n"
            "- Harga Web Kemitraan di Master Data adalah **nilai kontrak total**; "
            "perbedaan dapat berasal dari data yang belum sinkron atau pembulatan luas."
        )
        beda = web_valid[~web_valid["Harga Web Kemitraan (Rp)"].eq(web_valid["Harga Sewa (Rp)"])].copy()
        if not beda.empty:
            beda["Selisih (Web − Master) (Rp)"] = (
                beda["Harga Web Kemitraan (Rp)"] - beda["Harga Sewa (Rp)"]
            )
            beda = beda.reindex(
                beda["Selisih (Web − Master) (Rp)"].abs().sort_values(ascending=False).index
            )
            kolom_beda = [
                "Kode Lahan",
                "No. SPBU",
                "Region",
                "Luas (M2)",
                "Harga Sewa (Rp)",
                "Harga Web Kemitraan (Rp)",
                "Selisih (Web − Master) (Rp)",
            ]
            tampil_beda = beda.loc[:, kolom_beda].rename(
                columns={
                    "Luas (M2)": "Luas (m²)",
                    "Harga Sewa (Rp)": "Harga Master (Rp)",
                    "Harga Web Kemitraan (Rp)": "Harga Web (Rp)",
                    "Selisih (Web − Master) (Rp)": "Selisih (Rp)",
                }
            )
            st.caption(f"**{format_angka(len(tampil_beda))}** lahan punya harga berbeda (urut selisih terbesar).")
            st.dataframe(
                tampil_beda.head(200),
                use_container_width=True,
                hide_index=True,
                height=300,
                column_config={
                    "Luas (m²)": st.column_config.NumberColumn(format="%.2f"),
                    "Harga Master (Rp)": st.column_config.NumberColumn(format="%.0f"),
                    "Harga Web (Rp)": st.column_config.NumberColumn(format="%.0f"),
                    "Selisih (Rp)": st.column_config.NumberColumn(format="%.0f"),
                },
            )
            st.download_button(
                "Unduh selisih harga Master vs Web (Excel)",
                data=build_excel(tampil_beda, "Selisih Harga"),
                file_name="selisih_harga_master_vs_web.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="bench_download_beda",
            )

with st.expander("Catatan data & metodologi", expanded=False):
    st.markdown(
        "- **Sumber utama:** `nfr_master_lahan_gabungan.xlsx` (Master Lahan NFR) yang "
        "diperkaya Region/Provinsi/Kota dari dataset pengajuan serta atribut harga, "
        "Road Type, dan SES dari Web Kemitraan berdasarkan `Kode Lahan`.\n"
        "- **Populasi:** hanya lahan `Status Sewa = Tersewa` dengan `Harga Sewa (Rp) > 0`, "
        "`Luas (M2) > 0`, dan tanggal kontrak valid (durasi > 0). Lahan `Tersedia` dan "
        "harga 0 tidak dihitung.\n"
        "- **Rumus:** `Rp/m²/bulan = Harga Sewa (Rp) ÷ Luas (m²) ÷ Durasi kontrak (bulan)`; "
        "durasi = (Tanggal Berakhir Sewa − Tanggal Mulai Sewa) ÷ 30,4375 hari. "
        "Harga Sewa adalah nilai kontrak total, sehingga kontrak 2–3 tahun tidak boleh "
        "langsung dibagi 12.\n"
        "- **Benchmark:** median `Rp/m²/bulan` per **Region × Kategori Luas** "
        "(minimal 20 sampel; fallback median Region lalu median nasional). "
        "Median dipilih karena distribusi sangat miring dan sensitif outlier.\n"
        "- **Kategori luas:** ≤2 · 2–5 · 5–10 · 10–20 · 20–50 · 50–100 · >100 m². "
        "Harga per m² menurun tajam seiring luas, jadi perbandingan harus sekategori.\n"
        "- **Anomali:** Rendah <0,5× · Wajar 0,5–2× · Tinggi 2–5× · Ekstrem ≥5× "
        "terhadap benchmark baris tersebut. Ini indikasi awal untuk review, bukan vonis.\n"
        "- **Belum tersedia:** data harga jual lahan (hanya harga sewa yang ada di dataset)."
    )
