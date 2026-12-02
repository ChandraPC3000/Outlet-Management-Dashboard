"""Rekomendasi tenant NFR per SPBU: BVT (Red/Blue Ocean) + tenant existing."""

from __future__ import annotations

import difflib
import re

import pandas as pd
import streamlit as st

from src.config import BVT_PATH
from src.data_loader import load_izin_prinsip

STATUS_AKTIF = "Beroperasi"
STATUS_BERAKHIR = "Telah Berakhir"
STATUS_TERBIT = "Terbit"
STATUS_DIPAKAI = (STATUS_AKTIF, STATUS_BERAKHIR, STATUS_TERBIT)

# Kamus sinonim: kategori BVT -> kata kunci di data tenant Pertamina.
KEYWORDS = {
    "ATM": ["atm", "anjungan tunai"],
    "Bank Branch": ["bank", "bpr", "bprs", "kantor kas", "kantor cabang", "perbankan", "bank office"],
    "Drugstore": ["apotek", "pharmacy", "farmasi", "obat", "suplemen", "drugstore", "drug store"],
    "Minimarket": ["minimarket", "indomaret", "alfamart", "c store", "convenience", "kelontong", "grocery"],
    "Small Grocery Store": ["kelontong", "grocery", "toko kelontong", "indomaret", "alfamart"],
    "Small Grocery Store (Agent Bank)": ["agen bank", "bank", "kelontong", "grocery"],
    "Rice Shop": ["beras", "rice"],
    "Fruit Store": ["buah", "fruit"],
    "Water Store": ["air", "water", "depot air"],
    "Snack Shop": ["snack", "cemilan", "makanan ringan"],
    "Street Food Stall": ["street food", "kaki lima", "gerobak", "warung"],
    "Warung Tegal": ["warteg", "warung tegal"],
    "Warung Nasi": ["warung nasi", "nasi"],
    "Warung Nasi Padang": ["nasi padang", "padang"],
    "Warung Kopi": ["warung kopi", "kopi", "coffee"],
    "Warmindo": ["warmindo", "indomie", "mie"],
    "Angkringan": ["angkringan", "warung", "kaki lima"],
    "Restaurant": ["restoran", "restaurant", "rumah makan"],
    "Fast Food": ["fast food", "cepat saji", "kfc", "mcd", "burger", "pizza"],
    "Coffee Shop": ["kopi", "coffee", "cafe", "kafe"],
    "Cafe": ["cafe", "kafe", "kopi", "coffee"],
    "Tea-Based Drink Shop": ["teh", "tea", "es teh", "minuman"],
    "Juice Stand": ["jus", "juice", "buah"],
    "Cake and Bakery": ["bakery", "kue", "cake", "roti"],
    "Drinks Stall": ["minuman", "drinks", "es"],
    "Laundry Service": ["laundry", "dry cleaning", "cuci"],
    "Konter Pulsa and Accessories": ["pulsa", "konter", "handphone", "hp", "aksesoris", "seluler"],
    "Mobile Phone Store": ["toko hp", "handphone", "ponsel", "seluler"],
    "Salon": ["salon", "kecantikan", "beauty salon", "beauty studio"],
    "Barbershop": ["barbershop", "pangkas", "cukur"],
    "Traditional Haircut": ["barbershop", "pangkas", "cukur", "haircut"],
    "Beauty Clinic": ["klinik kecantikan", "beauty clinic", "perawatan kulit"],
    "Skincare and Cosmetic Store": ["skincare", "kosmetik"],
    "Perfume Store": ["parfum", "perfume"],
    "Clothing Store": ["pakaian", "clothing", "fashion", "butik"],
    "Traditional Tailor": ["penjahit", "tailor", "jahit"],
    "Bicycle Store": ["sepeda", "bicycle"],
    "Motorcycle Dealership": ["dealer motor", "motor", "sepeda motor"],
    "Car Dealership": ["dealer mobil", "mobil", "showroom"],
    "Steak House": ["steak"],
    "Car Repair and Sparepart": ["bengkel", "sparepart", "servis", "otomotif", "enduro", "nitrogen"],
    "Car Body Repair": ["body repair", "bengkel body", "ketok"],
    "Agricultural Supply Store": ["tani", "pertanian", "saprodi", "pupuk", "agri"],
    "Catering": ["katering", "catering"],
    "Food Hall": ["food hall", "food court"],
    "Herbal Medicine Store": ["jamu", "herbal", "obat herbal"],
    "Herbal Drinks Store": ["jamu", "herbal", "minuman herbal"],
    "Dental Clinic": ["klinik gigi", "dental", "gigi"],
    "Logistic Agent": ["logistik", "ekspedisi", "kurir", "agen logistik"],
    "Other C-Store": ["kelontong", "toko"],
    "Other Service": ["layanan"],
}

GENERIC_SUBS = {
    "kuliner", "others", "other", "other service", "lainnya", "fashion",
    "food on the go", "beauty and fashion service", "other financial service",
    "other c store", "other cstore", "agribisnis",
}

STRUCTURED_EXACT = {"bank branch", "drugstore", "atm"}

STOPWORDS = {
    "service", "store", "shop", "other", "and", "the", "of", "for", "with",
    "traditional", "small", "large", "modern", "food", "drink", "drinks",
    "center", "centre", "based", "agent",
}


def norm(s) -> str:
    s = str(s).lower()
    s = s.replace("&", " ").replace(" and ", " ").replace(" dan ", " ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def kw_in(kw: str, text: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", text) is not None


def split_kategori(value) -> list[str]:
    if value is None or pd.isna(value):
        return []
    return [x.strip() for x in str(value).split(",") if x.strip() and x.strip() != "-"]


@st.cache_data(show_spinner="Memuat data BVT per SPBU...")
def load_bvt_spbu() -> pd.DataFrame:
    df = pd.read_csv(BVT_PATH)
    df["No. SPBU"] = (
        df["No. SPBU"].astype("string").str.replace(r"\.0$", "", regex=True).str.strip()
    )
    for col in ("Red Ocean", "Blue Ocean"):
        df[col] = df[col].fillna("").astype("string")
    return df


@st.cache_data(show_spinner="Memuat tenant NFR...")
def load_tenant_nfr() -> pd.DataFrame:
    df = load_izin_prinsip()
    df["Status"] = df["Status"].fillna("").astype(str).str.strip()
    df = df[df["Status"].isin(STATUS_DIPAKAI)].copy()
    df["No. SPBU"] = (
        df["No. SPBU"].astype("string").str.replace(r"\.0$", "", regex=True).str.strip()
    )
    df["Tgl Mulai Sewa Lahan"] = pd.to_datetime(df["Tgl Mulai Sewa Lahan"], errors="coerce")
    df["Tgl Akhir Sewa Lahan"] = pd.to_datetime(df["Tgl Akhir Sewa Lahan"], errors="coerce")
    prio = {STATUS_AKTIF: 0, STATUS_TERBIT: 1, STATUS_BERAKHIR: 2}
    df["_prio"] = df["Status"].map(prio).fillna(9)
    df = df.sort_values(
        ["No. SPBU", "Nama Brand", "_prio", "Tgl Mulai Sewa Lahan"],
        ascending=[True, True, True, False],
    )
    df = df.drop_duplicates(["No. SPBU", "Nama Brand"], keep="first").reset_index(drop=True)
    df["Aksi"] = df["Status"].map({
        STATUS_AKTIF: "Pertahankan",
        STATUS_BERAKHIR: "Evaluasi extend / relokasi",
        STATUS_TERBIT: "Pastikan operasional",
    }).fillna("Evaluasi")
    return df


def _record(tenant_row) -> dict:
    text = norm(" ".join([
        str(tenant_row.get("Nama Brand", "")),
        str(tenant_row.get("Nama Tenant", "")),
        str(tenant_row.get("Kategori", "")),
        str(tenant_row.get("Sub Kategori", "")),
    ]))
    return {
        "brand": str(tenant_row.get("Nama Brand", "")).strip(),
        "tenant": str(tenant_row.get("Nama Tenant", "")).strip(),
        "spbu": str(tenant_row.get("No. SPBU", "")).strip(),
        "status": str(tenant_row.get("Status", "")).strip(),
        "kategori": str(tenant_row.get("Kategori", "")).strip(),
        "sub": str(tenant_row.get("Sub Kategori", "")).strip(),
        "tcat": norm(tenant_row.get("Kategori", "")),
        "tsub": norm(tenant_row.get("Sub Kategori", "")),
        "text": text,
        "tokens": set(text.split()),
    }


def score_match(kategori: str, rec: dict) -> float:
    cat = norm(kategori)
    tcat, tsub, text = rec["tcat"], rec["tsub"], rec["text"]

    if cat == "bank branch":
        if ("atm" in text or "atm" in tsub) and "kantor" not in text:
            return 0.0
        if "atm" in tsub and "bank office" not in tsub:
            return 0.0
    if cat == "atm" and "bank office" in tsub:
        return 0.0
    if cat == "drugstore" and "atm" in tsub:
        return 0.0
    if cat == "bicycle store" and "motor" in text:
        return 0.0
    if cat == "agricultural supply store" and any(x in text for x in ("lpg", "minimarket", "es teh", "es pisang")):
        return 0.0

    best = 0.0
    for kw in KEYWORDS.get(kategori, []):
        if not kw:
            continue
        if " " in kw:
            if kw in text:
                best = max(best, 0.9)
        elif kw in rec.get("tokens", set()):
            best = max(best, 0.9)
    if best >= 0.9:
        return best

    for f in (tcat, tsub, norm(rec["brand"])):
        if f and len(f) > 4 and f not in GENERIC_SUBS:
            r = difflib.SequenceMatcher(None, cat, f).ratio()
            if r > 0.78:
                best = max(best, r * 0.8)

    # Token overlap untuk kategori yang belum ada di kamus.
    tokens = {t for t in cat.split() if len(t) > 3 and t not in STOPWORDS}
    if tokens:
        hit = sum(1 for t in tokens if t in text)
        if hit:
            best = max(best, 0.55 + 0.1 * hit)
    return best


@st.cache_data(show_spinner="Menyiapkan rekomendasi...")
def rekomendasi_spbu(spbu: str, bvt_row: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    tenants = load_tenant_nfr()
    records = [_record(r) for r in tenants.to_dict("records")]
    blue = split_kategori(bvt_row.get("Blue Ocean"))
    red = split_kategori(bvt_row.get("Red Ocean"))

    def evaluate(kategori: str, jenis: str) -> dict:
        same, other = [], []
        for rec in records:
            s = score_match(kategori, rec)
            if s < 0.6:
                continue
            if rec["spbu"] == str(spbu):
                same.append(rec["brand"])
            else:
                other.append((s, rec["brand"], rec["spbu"], rec["status"]))
        same = sorted(set(same))
        other = sorted(other, key=lambda x: (-x[0], {"Beroperasi": 0, "Terbit": 1, "Telah Berakhir": 2}.get(x[3], 9), x[2]))
        seen, net = set(), []
        for _, brand, no, _ in other:
            if brand in seen:
                continue
            seen.add(brand)
            net.append(f"{brand} ({no})")
            if len(net) >= 5:
                break
        if jenis == "Blue Ocean":
            if same:
                saran = f"Sudah ada di SPBU ini ({', '.join(same)}) — peluang masih terbuka; pertahankan/perkuat atau tambah 1 tenant lagi."
            elif net:
                saran = f"Belum ada di SPBU ini; sudah ada di jaringan ({', '.join(net[:2])}) — peluang, contoh untuk didekati."
            else:
                saran = "Belum ada di SPBU ini maupun jaringan — cari tenant/brand baru."
        else:
            if same:
                saran = f"Sudah ada di SPBU ini ({', '.join(same)}) — pertahankan; jangan tambah brand sejenis."
            elif net:
                saran = f"Belum ada di SPBU ini, tetapi sudah ada di jaringan ({', '.join(net[:2])}) — pasar red ocean, hindari."
            else:
                saran = "Pasar sudah ramai (red ocean) — hindari, kecuali konsep sangat berbeda."
        return {
            "Kategori BVT": kategori,
            "Jenis": jenis,
            "Tenant di SPBU Ini": ", ".join(same) or "-",
            "Contoh di SPBU Lain": ", ".join(net) or "-",
            "Saran": saran,
        }

    blue_df = pd.DataFrame([evaluate(k, "Blue Ocean") for k in blue])
    red_df = pd.DataFrame([evaluate(k, "Red Ocean") for k in red])
    return blue_df, red_df


def ringkasan_semua_spbu(bvt: pd.DataFrame, tenants: pd.DataFrame) -> pd.DataFrame:
    status = tenants["Status"].fillna("").astype(str)
    aktif = (
        tenants[status.eq(STATUS_AKTIF)]
        .groupby("No. SPBU")["Nama Brand"]
        .apply(lambda s: ", ".join(sorted(set(s.dropna().astype(str)))))
    )
    berakhir = (
        tenants[status.eq(STATUS_BERAKHIR)]
        .groupby("No. SPBU")["Nama Brand"]
        .apply(lambda s: ", ".join(sorted(set(s.dropna().astype(str)))))
    )
    rows = []
    for _, r in bvt.iterrows():
        spbu = str(r["No. SPBU"])
        blue = split_kategori(r.get("Blue Ocean"))
        red = split_kategori(r.get("Red Ocean"))
        rows.append({
            "No SPBU": spbu,
            "Nama SPBU": r.get("Nama SPBU"),
            "Provinsi": r.get("Provinsi"),
            "Kota/Kabupaten": r.get("Kota/Kabupaten"),
            "Kelas BVT": r.get("Kelas BVT"),
            "Blue Ocean Score (%)": r.get("Blue Ocean Score (%)"),
            "Red Count": r.get("Red Count"),
            "Blue Count": r.get("Blue Count"),
            "Tenant Aktif": aktif.get(spbu, ""),
            "Tenant Berakhir": berakhir.get(spbu, ""),
            "Top 3 Blue Ocean": ", ".join(blue[:3]),
            "Top 3 Red Ocean": ", ".join(red[:3]),
        })
    return pd.DataFrame(rows)
