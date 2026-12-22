"""Entry point: konfigurasi halaman, CSS global, dan navigasi aplikasi."""

from __future__ import annotations

import importlib

import streamlit as st

# Streamlit Cloud kadang mempertahankan cache modul lama setelah redeploy.
# Reload config lebih dulu agar path dataset terbaru ikut terpakai, lalu modul
# lain yang mengimpor konstanta dari config.
import src.config as _config

importlib.reload(_config)
from src.config import (  # noqa: E402
    APP_ICON,
    APP_TITLE,
    LOGO_LIGHT_PATH,
    LOGO_PATH,
    STYLE_PATH,
)

import src.wilayah as _wilayah  # noqa: E402

importlib.reload(_wilayah)

from src import analytics as _analytics  # noqa: E402
from src import analysis_export as _analysis_export  # noqa: E402
from src import benchmark_harga as _benchmark_harga  # noqa: E402
from src import brightspace as _brightspace  # noqa: E402
from src import charts as _charts  # noqa: E402
from src import data_loader as _data_loader  # noqa: E402
from src import excel_export as _excel_export  # noqa: E402
from src import filters as _filters  # noqa: E402
from src import map_lokasi as _map_lokasi  # noqa: E402
from src import master_data as _master_data  # noqa: E402
from src import rekomendasi as _rekomendasi  # noqa: E402
from src import rekomendasi_ui as _rekomendasi_ui  # noqa: E402
from src import spbu_universe as _spbu_universe  # noqa: E402
from src import web_kemitraan as _web_kemitraan  # noqa: E402

importlib.reload(_master_data)
importlib.reload(_data_loader)
importlib.reload(_rekomendasi)
importlib.reload(_rekomendasi_ui)
importlib.reload(_spbu_universe)
importlib.reload(_filters)
importlib.reload(_analytics)
importlib.reload(_brightspace)
importlib.reload(_web_kemitraan)
importlib.reload(_benchmark_harga)
importlib.reload(_excel_export)
importlib.reload(_analysis_export)
importlib.reload(_charts)
importlib.reload(_map_lokasi)

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_css(path) -> None:
    """Sisipkan file CSS kustom ke aplikasi."""
    try:
        st.markdown(f"<style>{path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"File style `{path}` tidak ditemukan. Tampilan memakai tema bawaan.")


inject_css(STYLE_PATH)


def inject_color_scheme() -> None:
    """Selaraskan color-scheme CSS dengan tema aktif Streamlit (light/dark).

    Dengan color-scheme yang benar, semua pasangan light-dark() di style.css
    otomatis memakai warna yang sesuai: light = teks gelap, dark = teks terang.
    """
    try:
        theme_type = st.context.theme.type
    except Exception:
        return
    if theme_type in ("light", "dark"):
        st.markdown(
            "<style>:root, body, .stApp "
            f"{{ color-scheme: {theme_type} !important; }}</style>",
            unsafe_allow_html=True,
        )


inject_color_scheme()

if LOGO_PATH.exists():
    # Saat sidebar terbuka: logo putih (kontras di navy).
    # Saat sidebar ditutup: logo gelap (kontras di header terang).
    st.logo(
        str(LOGO_PATH),
        size="medium",
        icon_image=str(LOGO_LIGHT_PATH) if LOGO_LIGHT_PATH.exists() else None,
    )

load_data_or_stop = _data_loader.load_data_or_stop

# Muat data sekali di awal; halaman lain memakai cache yang sama sehingga
# tetap aman walau dibuka langsung lewat URL.
load_data_or_stop()

navigation = st.navigation(
    {
        "Ringkasan": [
            st.Page("src/pages/home.py", title="Home", icon=":material/dashboard:", default=True),
            st.Page("src/pages/director_summary.py", title="Director Summary", icon=":material/insights:"),
        ],
        "Lahan & Mitra": [
            st.Page("src/pages/ketersediaan.py", title="Ketersediaan Lahan", icon=":material/landscape:"),
            st.Page("src/pages/occupancy.py", title="Occupancy Rate", icon=":material/percent:"),
            st.Page("src/pages/lahan_sewa.py", title="Lahan & Sewa", icon=":material/handshake:"),
            st.Page("src/pages/brightspace.py", title="Data Brightspace", icon=":material/dataset:"),
            st.Page("src/pages/web_kemitraan.py", title="Data Web Kemitraan", icon=":material/public:"),
            st.Page("src/pages/bandingkan_lahan.py", title="Bandingkan Data Lahan", icon=":material/compare_arrows:"),
            st.Page("src/pages/benchmark_harga.py", title="Benchmark Harga Sewa", icon=":material/price_check:"),
        ],
        "Komersial": [
            st.Page("src/pages/nilai_sewa.py", title="Nilai Sewa", icon=":material/payments:"),
            st.Page("src/pages/management_fee.py", title="Management Fee", icon=":material/receipt_long:"),
        ],
        "Lokasi & BVT": [
            st.Page("src/pages/lokasi.py", title="LOKASI Intelligence", icon=":material/location_on:"),
        ],
        "Eksplorasi": [
            st.Page("src/pages/data_explorer.py", title="Data Explorer", icon=":material/table_view:"),
        ],
        "Operasional": [
            st.Page("src/pages/lead_time.py", title="Lead Time", icon=":material/schedule:"),
        ],
    }
)
navigation.run()
