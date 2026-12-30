# NFR Analytics Pro

Dashboard **Streamlit** untuk memantau ekosistem Non-Fuel Retail (NFR) di SPBU
Pertamina: pengajuan **Izin Prinsip**, **Master Lahan**, **Sewa Lahan**,
**occupancy rate**, **nilai sewa**, **management fee**, **lead time** perizinan,
dan **ketersediaan lahan** untuk mitra.

Snapshot data: **3 Desember 2026** · Ketersediaan lahan: **Desember 2026**.

Aplikasi otomatis memakai file bertanggal terbaru di folder `Data/`, jadi update
mingguan cukup menaruh file baru di sana tanpa mengubah kode.

## Halaman & analisis

| Halaman | Yang bisa dilihat |
| --- | --- |
| **🏠 Home** | KPI lintas dataset (46.523 pengajuan, **6.594 SPBU Pertamina**, occupancy lahan 83,2%, nilai sewa lahan Rp 1,19 T), funnel tahapan, komposisi status, occupancy per region, tren pengajuan bulanan, jadwal kontrak berakhir, nilai sewa per kategori |
| **📊 Director Summary** | Analisis satu SPBU: lokasi, KPI izin, sewa per brand, status pengajuan, lahan & kontrak sewa outlet tersebut, aging/lead time, dan detail lengkap |
| **🔎 Data Explorer** | Telusuri seluruh pengajuan izin dengan filter Region, Kategori, Status, Tipe Brand, kata kunci, dan rentang tanggal; unduh CSV |
| **🧭 Ketersediaan Lahan** | Daftar lahan tersedia untuk mitra: filter provinsi/kota/road type/SES/luas/volume/PIC, analisis sebaran, dan unduh Excel format mitra |
| **📈 Occupancy Rate** | Persentase lahan tersewa per SPBU (tersewa ÷ (tersewa + tersedia)), gauge, sebaran SPBU penuh/sebagian/kosong, occupancy per Region/Provinsi/Kab-Kota, heatmap, scatter, top/bottom SPBU |
| **💰 Nilai Sewa** | Nilai sewa per Region/Provinsi/Kab-Kota, kategori, sub kategori, tipe brand, brand, status, top SPBU, heatmap kategori × tipe brand, dan tren bulanan |
| **💳 Management Fee** | `Nominal Fee` per wilayah, kategori, tipe brand, brand, status, top SPBU, heatmap, tren bulanan, sebaran nilai fee, dan rasio fee terhadap harga sewa |
| **🗺️ LOKASI Intelligence** | Peta GIS SPBU + BVT Red/Blue Ocean, skor peluang, kategori pesaing/peluang, filter Reguler/Non-Reguler, tipe SPBU, wilayah, road type, SES, dan tautan Google Maps |
| **🏞️ Lahan & Sewa** | Occupancy lahan per region, status approval, top tenant by nilai sewa, sebaran luas vs harga, kontrak sewa berjalan, jadwal berakhir 12 bulan, nilai sewa per kategori/tipe brand |
| **🛰️ Data Brightspace** | Ringkasan lahan SPBU dari data Brightspace: 34.012 lahan, 5.924 vacant, 28.088 tersewa, sebaran posisi lahan & brand |
| **🌐 Data Web Kemitraan** | Ringkasan sheet `Master Data` kajian NFR EBT: 26.219 baris, 5.789 SPBU, 20.417 tersewa, 5.802 vacant, plus harga sewa & atribut lokasi |
| **🔀 Bandingkan Data Lahan** | Perbandingan Web Kemitraan vs Brightspace: KPI, kecocokan `Kode Lahan`, dan daftar status berbeda |
| **💹 Benchmark Harga Sewa** | Benchmark Rp/m²/bulan dari kontrak `Tersewa`, median per Region × kategori luas, deteksi anomali/gap, kalkulator benchmark (termasuk benchmark manual), detail lahan, dan konsistensi harga vs Web Kemitraan |
| **⏱️ Lead Time** | Funnel tahapan, aging pending per tahap/status, kepatuhan SLA (`Batas`), pending per region, daftar pending terlama, unduh CSV |

## Dataset

File yang dibaca aplikasi ada di folder `Data/`:

| File | Baris | Isi utama |
| --- | ---: | --- |
| `Pengajuan NFR Izin Prinsip 03-December-2026.xlsx` | 48.720 | 15 status, tahapan, SLA, nilai sewa |
| `NFR Master Lahan 03-December-2026.xlsx` | 5.837 | Lahan `Tersedia` Desember 2026 |
| `nfr_master_lahan_gabungan.xlsx` | 33.611 | AgentLand (backend) + fallback Master Lahan Desember/November |
| `AgentLand.xls` (sumber lokal, tidak di-commit) | 36.676 | Database lahan backend: `LandCode`, `NomorAgen`, `StatusRental`, tenant, tanggal, luas |
| `Data/reference/NFR Master Lahan 09-November-2026.xlsx` | 35.989 | Snapshot penuh November; sumber baris Tersewa |
| `Pengajuan NFR Sewa Lahan 03-December-2026.xlsx` | 20.849 | Kontrak berjalan, status izin, periode & nilai sewa |
| `Data Lead Time NFR.xlsx` | 10 sheet | Resume, funnel, aging per tahap/status, detail pending, dataset turunan, metodologi |
| `Ketersediaan Lahan NFR - Desember 2026.xlsx` | 5.749 | Lahan tersedia + PIC (sanitized, tanpa kolom classified) |
| `spbu_master.csv` | 15.103 | Master SPBU dari List Lembaga Penyalur + Status Level (Ketersediaan Lahan NFR & Progres Pertamina Way 2.0): jenis lembaga, tipe SPBU, wilayah, koordinat (tanpa PIC) |
| `bvt_spbu.csv` | 6.787 | BVT 34 provinsi: Red/Blue Ocean, skor, kelas, road type, SES, koordinat |
| `brightspace_lahan.csv` | 34.010 | Detail lahan Brightspace: `LandCode`, luas, posisi lahan, periode sewa, status, brand, deskripsi |
| `web_kemitraan_lahan.csv` | 26.219 | Sheet `Master Data` Web Kemitraan + `Harga Sewa (Rp)`, `Tipe SPBU`, `Kelas SPBU`, `Road Type`, `SES` (diperkaya oleh `scripts/enrich_web_kemitraan.py`) |

### Update data mingguan

Aplikasi **otomatis memilih file bertanggal terbaru** di `Data/`, jadi tidak perlu
mengubah kode setiap minggu. Setelah mengunduh tiga file NFR baru (dan file
`Ketersediaan Lahan NFR - <Bulan> <Tahun>.xlsx` bila ada):

```powershell
python scripts/update_data.py --source "C:\Users\acer\Downloads" --push
```

Skrip menyalin file terbaru, menghapus versi lama dengan jenis yang sama,
menyanitasi Ketersediaan Lahan (membuang kolom classified), membangun ulang
`Data Lead Time NFR.xlsx`, lalu commit & push. Streamlit Cloud akan redeploy
otomatis dari `main`. Tanpa `--push`, perubahan hanya disiapkan secara lokal
untuk diperiksa dulu.

## Occupancy rate

Halaman **📈 Occupancy Rate** menghitung per SPBU:

```
Occupancy (%) = lahan tersewa ÷ (lahan tersewa + lahan tersedia) × 100
```

- Hanya lahan berstatus `Tersewa`/`Tersedia` yang masuk perhitungan; status lain
  tidak masuk pembilang maupun penyebut.
- Agregasi Region/Provinsi/Kab-Kota memakai **weighted** (total tersewa ÷ total
  lahan di wilayah itu), bukan rata-rata persentase. Rata-rata per SPBU
  ditampilkan terpisah sebagai pembanding.
- Default agregasi **Region**; filter wilayah bertingkat Region → Provinsi →
  Kab./Kota.
- Visual: gauge occupancy total, donut SPBU penuh/sebagian/kosong, bar per
  wilayah, heatmap distribusi occupancy, scatter total lahan vs occupancy, serta
  top/bottom 10 SPBU (dengan ambang minimum total lahan).
- Snapshot AgentLand: 5.965 SPBU, occupancy weighted **83,1%**, rata-rata per
  SPBU 82,5%; 3.133 SPBU penuh dan 462 SPBU di bawah 50%.
- Tombol unduh menghasilkan **`nfr_occupancy_per_spbu_Desember 2026.xlsx`**
  (XlsxWriter, 4 sheet): `Data` berisi daftar lahan SPBU **Reguler**
  (Tersedia + Tersewa), `OR_Lahan` berisi pivot status lahan per 8 region +
  `Grand Total` (`Occupancy Rate = Tersewa ÷ Grand Total`), `OR_SPBU` berisi
  **SPBU Memiliki NFR vs SPBU Belum Memiliki NFR** per region + `% Memiliki NFR`,
  dan `Info`. File selalu berisi seluruh SPBU Reguler, tidak mengikuti filter
  tampilan.

## Nilai sewa & management fee

**💰 Nilai Sewa** memakai `Total Harga Sewa` dari Pengajuan Sewa Lahan dan
menyediakan analisis per wilayah (Region/Provinsi/Kab-Kota), kategori, sub
kategori, tipe brand (`Jenis Brand`), brand, status sewa/izin, top SPBU,
heatmap kategori × tipe brand, dan tren nilai sewa per bulan mulai. Total nilai
sewa: **Rp 1,19 T** dari 26.814 kontrak.

**💳 Management Fee** memakai `Nominal Fee` dari Pengajuan Izin Prinsip dengan
dimensi yang sama: wilayah, kategori, tipe brand, brand, status, tahapan, top
SPBU, heatmap kategori × tipe brand, tren bulanan, serta sebaran nilai fee.
- Total fee: **Rp 54,30 M** dari 21.832 transaksi ber-fee.
- 24.691 pengajuan bernilai fee 0; tidak dihitung sebagai transaksi ber-fee,
  tetapi total fee tetap dihitung dari seluruh baris.
- `Fee Ratio (%) = Nominal Fee ÷ Total Harga Sewa × 100`; hanya indikasi karena
  rasio bisa ekstrem saat harga sewa 0.

## Benchmark harga sewa lahan

Halaman **💹 Benchmark Harga Sewa** menghitung harga sewa lahan NFR per m² per
bulan dari kontrak berstatus `Tersewa` di Master Lahan NFR (`nfr_master_lahan_gabungan.xlsx`).

```
Rp/m²/bulan = Harga Sewa (Rp) ÷ Luas (m²) ÷ Durasi kontrak (bulan)
Durasi (bulan) = (Tanggal Berakhir Sewa − Tanggal Mulai Sewa) ÷ 30,4375 hari
```

- **Harga Sewa adalah nilai kontrak total**, bukan harga per tahun. Kontrak
  2–3 tahun tidak boleh langsung dibagi 12; karena itu durasi kontrak dipakai.
- **Populasi valid:** `Status Sewa = Tersewa`, `Harga Sewa > 0`, `Luas > 0`,
  dan durasi kontrak valid. Snapshot Desember 2026: **17.909 lahan**, **4.928 SPBU**,
  median **Rp 173.267/m²/bulan** (P25–P75: Rp 63.411–Rp 383.075), total nilai
  sewa kontrak Rp 1,17 T.
- **Benchmark:** median `Rp/m²/bulan` per **Region × Kategori Luas** (≤2, 2–5,
  5–10, 10–20, 20–50, 50–100, >100 m²), minimal 20 sampel; fallback median
  Region lalu median nasional. Median dipilih karena distribusi sangat miring.
  Harga per m² turun tajam seiring luas (median ≤2 m² Rp 792 rb vs >100 m² Rp 12 rb).
- **Deteksi anomali:** `Rasio = Harga per m²/bln ÷ Benchmark`; kategori
  Rendah `<0,5×` (4.155 lahan), Wajar `0,5–2×` (10.031), Tinggi `2–5×` (2.812),
  Ekstrem `≥5×` (911). “Selisih indikatif” = kelebihan nilai kontrak di atas
  benchmark untuk anomali tinggi/ekstrem.
- **Kalkulator:** input luas & harga (per tahun/bulan), benchmark otomatis
  (median NFR Region/Nasional + kategori luas) atau **manual** (mis. Rp 20.833/m²/bln
  dari *Rental Price of Shophouse*). Contoh: 8 m², Rp 5.000.000/tahun → Rp 52.083/m²/bln;
  terhadap benchmark manual Rp 20.833 → **+150% (2,5×)**.
- **Konsistensi sumber:** 12.180 dari 17.909 lahan benchmark juga ada di Web
  Kemitraan dengan harga > 0; harga Master Lahan sama dengan Web pada 11.125
  lahan (91,3%). Harga Web di Master Data juga nilai kontrak total, sehingga
  perbandingan memakai harga kontrak yang sama.
- **Belum tersedia:** data harga jual lahan; halaman ini hanya menganalisis harga sewa.

Perkaya ulang `Data/web_kemitraan_lahan.csv` dari file mentah kajian NFR EBT:

```powershell
python scripts/enrich_web_kemitraan.py --source "F:\List Kebutuhan Data Kajian NFR EBT.xlsx"
```

## LOKASI Intelligence, master & BVT

Halaman **🗺️ LOKASI Intelligence** menggabungkan master SPBU, BVT 34 provinsi,
dan peta.

**Master SPBU** (`spbu_master.csv`) berasal dari *List Lembaga Penyalur
13 Oktober 2026*:
- 15.103 SPBU; **6.525 SPBU Reguler**; sisanya PERTASHOP, SPBU Kompak, Mini,
  Modular, SPBUN, SPBB, AMT, dan SPBU T.
- **Total SPBU Pertamina = 6.594** = 6.525 Reguler + **69 SPBU existing** di luar
  Reguler yang muncul di file izin/lahan/sewa/ketersediaan (union, bukan
  penjumlahan). Angka ini dipakai di KPI Home.
- Halaman lain tetap menampilkan jumlah SPBU sesuai konteks datanya (mis. “SPBU
  dengan Fee”, “SPBU dengan Lahan”) dan mencantumkan denominator SPBU Pertamina 6.594.
- `Tipe SPBU` dinormalisasi: COCO, CODO, DODO; varian `CODO I`, `CODO II`,
  `CODO Lite` dilebur menjadi `CODO`.
- Nomor PIC/email/telepon **tidak** disertakan di master yang di-commit.

**Filter Status Level, Tipe SPBU & Tipe Brand** ada di seluruh halaman analisis:

- **Status Level** diambil dari `Ketersediaan Lahan NFR - <Bulan> <Tahun>`
  (kolom `Kelas SPBU`) dan `Daftar Progres SPBU Pertamina Way 2.0 - 29 Oktober
  2026` (kolom `KELAS SPBU` pada sheet Pasti Pas & BOA). Nilai yang dipakai:
  **Pasti Pas Excellent, Pasti Pas Good, Basic**. Peta disimpan di
  `Data/status_level.csv`; DDMS hanya menjadi fallback untuk SPBU yang belum
  tercakup.
- **Tipe SPBU** dari `Ownership` di List/DDMS, dinormalisasi menjadi COCO, CODO,
  DODO, Lainnya. Filter ini juga menjadi warna titik pada semua peta.
- **Tipe Brand** (Nasional, Lokal, UMKM, Internasional, Pameran) tidak tersedia
  di List maupun DDMS, sehingga diambil dari kolom `Tipe Brand` pada Izin
  Prinsip dan `Jenis Brand` pada Sewa Lahan.
- Pada halaman level SPBU (Occupancy, Ketersediaan Lahan, Master Lahan, LOKASI
  Intelligence, Director Summary), filter **Tipe Brand** berarti “SPBU yang
  memiliki tenant dengan tipe brand tersebut”.
- Pada halaman transaksi (Data Explorer, Management Fee, Nilai Sewa, Lead Time),
  filter Tipe Brand memfilter baris transaksi secara langsung.

**Peta OpenStreetMap** juga tersedia di seluruh halaman analisis, bukan hanya
LOKASI Intelligence. Peta generik (`src/map_spbu.py`) memakai zoom behavior yang
sama: zoom out menampilkan lingkaran region, zoom in menampilkan titik/cluster
SPBU. Warna titik mengikuti **Tipe SPBU**; titik di-deduplikasi per SPBU dan
popup menampilkan jumlah baris data, Status Level, dan tautan Google Maps.

**Enrichment otomatis:** semua loader (Izin Prinsip, Master Lahan, Sewa Lahan,
Ketersediaan Lahan) mengisi kolom kosong/`#N/A`/`-`/`NULL` dari master:
Provinsi, Kota/Kabupaten, Kecamatan, Desa/Kelurahan, Alamat, Latitude, Longitude,
Nama SPBU, Jenis Lembaga Penyalur, Tipe SPBU, dan flag Reguler. Nilai yang sudah
ada tidak ditimpa.

**Normalisasi nama wilayah** (`src/wilayah.py`) menyatukan varian yang merujuk
tempat sama sebelum data dipakai halaman mana pun:
- `Kodya`/`Kod.`/`Kota Administrasi` → `Kota`; `Kab.`/`Kab` → `Kabupaten`.
- Nama tanpa prefiks seperti `Bangka Tengah` dilengkapi menjadi
  `Kabupaten Bangka Tengah`; nama kota tetap `Kota ...`.
- Dataset BVT yang banyak menulis nama tanpa prefiks diselaraskan dengan master
  (`Karawang` → `Kabupaten Karawang`, `Jakarta Timur` → `Kota Jakarta Timur`).
- `Nanggroe Aceh Daruss` → `Aceh`, `Bangka-Belitung` → `Kepulauan Bangka
  Belitung`, dan kapitalisasi diseragamkan (`SUMATERA UTARA` → `Sumatera Utara`).
- Kecamatan/desa ditulis title case agar `MEDAN BARAT` dan `Medan Barat` tidak
  muncul sebagai dua pilihan.

**BVT** (`bvt_spbu.csv`) dari *SPBU_All_34_Provinces_20261016*:
- 6.787 SPBU, 34 provinsi; Red Ocean 3.176, Blue Ocean 2.517, Peluang Campuran
  1.094.
- **Red Ocean** = bisnis sekitar yang sudah jenuh/banyak pesaing; **Blue Ocean**
  = kategori usaha yang masih minim pesaing.
- `Blue Ocean Score (%) = Blue Count ÷ (Red Count + Blue Count) × 100`;
  ≥50 Blue Ocean, 1–49 Peluang Campuran, 0 Red Ocean.
- Rekomendasi utama untuk mitra adalah **Blue Ocean**; **Red Ocean** tetap
  disediakan sebagai pilihan praktik lapangan/owner.
- Cakupan default **Reguler** (6.525 SPBU), bisa diganti **Semua** atau
  **Non-Reguler**.

**Peta & tilok:** peta memakai **Folium + tile OpenStreetMap** (marker cluster).
Saat zoom out (≤5) hanya tampil **8 lingkaran besar per region** (Sumbagut s/d
Maluku Papua) dengan label dan komposisi BVT; zoom in menampilkan titik/cluster
SPBU. Koordinat diambil dari master Lembaga Penyalur; jika tidak valid, fallback
ke BVT. Kolom Longitude/Latitude pada file BVT asli tertukar dan sudah dikoreksi.
Setiap SPBU punya tautan **Google Maps** (`https://www.google.com/maps?q=lat,lon`)
untuk verifikasi. Geocoding massal ke Google Maps membutuhkan API key.

## Ketersediaan lahan untuk mitra

Halaman **🧭 Ketersediaan Lahan** dipakai saat mitra meminta daftar lahan NFR
yang masih tersedia untuk outlet baru.

- **Sumber:** `Ketersediaan Lahan NFR - November 2026.xlsx` (hanya
  `Status Sewa = Tersedia`), 5.726 lahan di 2.833 SPBU.
- **Duplikat:** satu `Kode Lahan` yang terdiri dari beberapa pecahan luas
  digabung menjadi satu baris; luasnya dijumlahkan (total luas tidak berubah).
- **PIC lengkap:** `Kontak PIC SPBU` = nomor owner/manager (kolom **T** *List
  Lembaga Penyalur 13 Oktober 2026*), `No Kantor SPBU` = nomor kantor (kolom
  **V**). Tersedia untuk 5.678 baris (98,6% SPBU).
- **Lahan 0 m²** disembunyikan secara default (149 baris) dan bisa dimunculkan
  lewat checkbox filter.
- **Luas lahan** memakai dua input angka manual **minimum–maksimum** (bisa
  diketik langsung), bukan slider panjang; angka otomatis dibalik bila min > max.
- **Kolom classified tidak pernah ditampilkan/diekspor:** harga sewa, tipe
  SPBU, kelas SPBU, GES, dan fasilitas EV.

**Format unduhan** mengikuti contoh `Ketersediaan Lahan NFR Buat Momoyo -
November 2026.xlsx`: header biru di baris 4, grup `Volume (KL) / Month` dan
`Transaksi / Month` di baris 3, autofilter, freeze pane, plus sheet **Catatan**.
Filter yang aktif di halaman ikut diterapkan ke file yang diunduh.

> **Privasi:** nomor PIC dan data lokasi ikut tampil di aplikasi publik. File
> mentah yang memuat kolom classified **tidak** di-commit; yang masuk repo hanya
> versi sanitized. Pertimbangkan repo/app privat atau autentikasi bila nomor PIC
> tidak boleh diakses publik.

## Struktur proyek

```
app.py                          # page config, CSS, navigasi (st.navigation)
src/
├── config.py                   # path dataset, kolom wajib, palet warna
├── data_loader.py              # load + validasi + cache seluruh dataset
├── analytics.py                # lead time, lahan, sewa, ketersediaan, PIC
├── benchmark_harga.py          # benchmark Rp/m²/bln, kategori luas, anomali
├── brightspace.py              # data Brightspace
├── web_kemitraan.py            # data Web Kemitraan (termasuk harga sewa)
├── analysis_export.py          # ekspor analisis multi-sheet
├── master_data.py              # master SPBU, BVT, enrichment kolom kosong
├── wilayah.py                  # normalisasi provinsi/kota/kecamatan/desa
├── map_spbu.py                 # peta OSM generik untuk semua section
├── spbu_universe.py            # total SPBU Reguler + existing (6.594)
├── charts.py                   # builder grafik Plotly
├── filters.py                  # filter sidebar
├── formatting.py               # format rupiah/angka/tanggal
├── exports.py                  # export Excel format mitra (XlsxWriter)
├── occupancy_export.py         # generator Excel occupancy (Data + OR_Lahan)
└── pages/
    ├── home.py
    ├── director_summary.py
    ├── data_explorer.py
    ├── ketersediaan.py
    ├── occupancy.py
    ├── lahan_sewa.py
    ├── nilai_sewa.py
    ├── management_fee.py
    ├── lokasi.py
    ├── brightspace.py
    ├── web_kemitraan.py
    ├── bandingkan_lahan.py
    ├── benchmark_harga.py
    └── lead_time.py
scripts/
├── build_lead_time.py          # regenerasi file lead time Excel
├── build_ketersediaan.py       # sanitasi + gabung PIC ketersediaan lahan
├── build_lokasi.py             # master SPBU + dataset BVT
├── enrich_web_kemitraan.py     # tambah harga sewa & atribut ke CSV Web Kemitraan
└── update_data.py              # salin 3 file NFR terbaru + rebuild + push
tests/smoke_test.py             # smoke test AppTest
Data/                           # dataset yang dipakai aplikasi
assets/style.css                # tema gelap
```

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Buka <http://localhost:8501>. Jalankan dari root repo agar path `Data/` benar.

### Regenerasi file turunan

```bash
python scripts/build_lead_time.py
python scripts/build_status_level.py
python scripts/build_master_lahan_gabungan.py
python scripts/build_ketersediaan.py
python scripts/enrich_web_kemitraan.py
```

`build_master_lahan_gabungan.py` memakai **AgentLand.xls** (database lahan
backend terbaru) sebagai sumber utama: satu baris terbaru per `LandCode`,
status `Tersewa`/`Tersedia` dari `StatusRental`. Kode lahan yang belum ada di
AgentLand diisi dari `NFR Master Lahan` terbaru dan baris `Tersewa` snapshot
`Data/reference/NFR Master Lahan 09-November-2026.xlsx`. Hasilnya dipakai
sebagai `LAHAN_PATH`; halaman Occupancy menambahkan SPBU berstatus `Beroperasi`
di Sewa Lahan/Izin Prinsip yang belum tercatat Tersewa.

`build_ketersediaan.py` membutuhkan dua file mentah lokal (tidak di-commit):
`Ketersediaan Lahan NFR - Desember 2026.xlsx` dan `List Lembaga Penyalur
13 Oktober 2026.xlsx`. Output-nya adalah versi sanitized di `Data/`.

`build_lokasi.py` membutuhkan `List Lembaga Penyalur 13 Oktober 2026.xlsx`,
`SPBU_All_34_Provinces_20261016.xlsx`, dan `datatarikanmasterddms_terupdate.xlsx`
(fallback Status Level), lalu menulis `spbu_master.csv` + `bvt_spbu.csv`.
Status Level utama dibangun lebih dulu oleh `build_status_level.py` dari file
Ketersediaan dan Daftar Progres Pertamina Way 2.0 (`Data/status_level.csv`).

### Smoke test

```bash
python tests/smoke_test.py
```

Menjalankan halaman utama dan **Benchmark Harga Sewa** lewat `streamlit.testing.v1.AppTest`
(tanpa browser), termasuk uji kolom classified tidak bocor, rumus occupancy, master/BVT,
struktur file Excel mitra, serta interaksi filter, kalkulator benchmark, dan pencarian
lahan di halaman benchmark.

## Metodologi lead time

Dataset pengajuan **tidak memuat timestamp transisi tahap** (SBM, SAM, MS3,
management fee, invoice). Karena itu:

- **Lead time berjalan (aging)** = tanggal snapshot − `Tgl Pengajuan`.
- **Status → tahap**: `Menunggu Verifikasi SBM/SAM` → Verifikasi Dokumen;
  `Menunggu Verifikasi MS3` → Verifikasi MS3; `Menunggu Pembayaran`, `Input
  Nominal`, `Revisi Pembayaran`, `Menunggu Verifikasi` → Management Fee;
  `Verifikasi Pembayaran` → Pembayaran Invoice; `Terbit` → Penerbitan.
- **SLA/Batas** hanya tersedia untuk 717 baris.
- Lead time antar tahap sebagai selisih tanggal masuk-keluar tahap **tidak bisa**
  dihitung dari file ini. Jika tersedia export mentah workflow November (sheet
  `Dataset`, `Verifikasi SBM/SAM/MS3`, `Pembayaran`), analisis tahap penuh dapat
  dibuat seperti versi 22 Oktober 2026.

## Catatan kualitas data

- 4.222 baris memiliki `ID Pengajuan` duplikat (umumnya re-submission/revisi
  brand) — tidak dihapus otomatis.
- 14.732 baris `Total Harga Sewa` = 0; 7.662 izin tanpa `Tgl Berakhir Izin Prinsip`.
- 45.286 baris `SLA` = 0.
- 544 baris Master Lahan tidak bisa dipetakan ke region karena `No. SPBU` tidak
  ada di dataset pengajuan.
- Ketersediaan lahan: 54 baris tanpa nomor PIC; 149 lahan berluas 0 m².
- Benchmark harga sewa: 17.909 lahan valid; 180 lahan berharga per m² di atas P99
  (Rp 5,00 jt/m²/bln) dan sebagian outlier berasal dari luas sangat kecil
  (0,01–0,04 m²) atau nilai kontrak tidak wajar — perlu verifikasi.
- Harga Sewa di Master Lahan/Web Kemitraan adalah nilai kontrak total; durasi
  kontrak bervariasi (median 12 bulan, ada 24–60 bulan).
- Belum ada data harga jual lahan di dataset.
- Dataset berisi data operasional; pertimbangkan ulang sebelum repo dijadikan
  publik.

## Dashboard cleansing publik (GitHub Pages)

Dua dashboard statis interaktif (Plotly.js) untuk audit kualitas data pengajuan NFR,
disajikan dari folder `docs/cleansing/` melalui GitHub Pages:

- **Cleansing Pelumas:** <https://chandrapc3000.github.io/Outlet-Management-Dashboard/cleansing/pelumas.html>
- **Duplicate Brand (Lokal, UMKM, Pameran):** <https://chandrapc3000.github.io/Outlet-Management-Dashboard/cleansing/duplicate-brand.html>
- **Landing:** <https://chandrapc3000.github.io/Outlet-Management-Dashboard/cleansing/>

Kedua dashboard **live** dari Google Sheets: membaca langsung sheet `Pelumas` (gid
`1647165111`) dan `Duplicate Brand` (gid `1538555638`) melalui export CSV publik.
Perubahan di spreadsheet otomatis tampil (auto-refresh 60 detik + tombol **Muat ulang**);
jika akses live gagal, dashboard memakai snapshot tertanam sebagai fallback.

Dashboard hanya memuat data agregat dan kunci SPBU/tenant yang di-hash (tanpa nama
tenant dan nomor SPBU). Sumber: Spreadsheet Data Cleansing NFR — sheet `Pelumas`
dan `Duplicate Brand`.

## Deployment

Cocok untuk Streamlit Community Cloud / Codespaces (devcontainer Python 3.11,
port 8501). Pilih `app.py` sebagai main file; dependency terpasang dari
`requirements.txt`.
