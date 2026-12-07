"""Buat file pivot 'SPBU yang Tidak Ditampilkan di Brightspace'.

Sheet utama berisi PivotTable dari data poin 1-4. Klik 2x pada angka/total
untuk membuka sheet detail berisi list data (fitur bawaan Excel).

Output:
  F:/SPBU yang Tidak Ditampilkan di Brightspace.xlsx
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import win32com.client  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

from src.occupancy_export import REGION_LABEL, _region_dari_provinsi  # noqa: E402
from src.wilayah import normalisasi_kota, normalisasi_provinsi  # noqa: E402

OUTPUT = Path(r"F:/SPBU yang Tidak Ditampilkan di Brightspace.xlsx")
STP = Path(r"F:/stp_Bright_List_Lahan.xlsx")
AGENT = Path(r"F:/AgentLand.xls")
SPBU_NFR = Path(r"F:/SPBU_NFR.xlsx")
MASTER = ROOT / "Data" / "spbu_master.csv"


def nid(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


def _master_map() -> pd.DataFrame:
    m = pd.read_csv(MASTER, dtype={"No. SPBU": str}, encoding="utf-8-sig")
    m["No. SPBU"] = nid(m["No. SPBU"])
    m["Region"] = (
        m["Provinsi"].map(normalisasi_provinsi).map(_region_dari_provinsi)
    )
    return m[
        [
            "No. SPBU",
            "Nama SPBU",
            "Region",
            "Provinsi",
            "Kota/Kabupaten",
            "Latitude",
            "Longitude",
        ]
    ].drop_duplicates("No. SPBU").rename(
        columns={
            "No. SPBU": "No SPBU",
            "Latitude": "Latitude_master",
            "Longitude": "Longitude_master",
        }
    )


def _rows(
    df: pd.DataFrame,
    no: str,
    pemeriksaan: str,
    basis: str,
    tipe: str,
    id_col: str | None = None,
) -> list[dict]:
    out: list[dict] = []
    for i, d in enumerate(df.to_dict("records"), start=1):
        out.append(
            {
                "No": no,
                "Pemeriksaan": pemeriksaan,
                "Basis Data": basis,
                "Label": f"{no} | {pemeriksaan} | {basis}",
                "Tipe Hitungan": tipe,
                "ID Record": (
                    str(d.get(id_col, "")) if id_col else f"{no}-{i:06d}"
                ),
                "No SPBU": d.get("No SPBU", ""),
                "Kode Lahan": d.get("Kode Lahan", ""),
                "Nama SPBU/Tenant": d.get("Nama", ""),
                "Region": d.get("Region", ""),
                "Provinsi": d.get("Provinsi", ""),
                "Kota/Kab": d.get("Kota/Kab", ""),
                "Status": d.get("Status", ""),
                "Harga Sewa (Rp)": d.get("Harga", ""),
                "Latitude": d.get("Latitude", ""),
                "Longitude": d.get("Longitude", ""),
                "Keterangan": "",
            }
        )
    return out


def build_source() -> pd.DataFrame:
    master = _master_map()
    rec: list[dict] = []

    # --- STP land ---------------------------------------------------------
    stp = pd.read_excel(STP, sheet_name="Sheet1", dtype={"LandCode": str})
    stp.columns = [str(c).strip() for c in stp.columns]
    stp["Kode Lahan"] = nid(stp["LandCode"])
    stp["No SPBU"] = stp["Kode Lahan"].str.split("-").str[0].str.strip()
    stp["Harga"] = pd.to_numeric(stp["RentalPrice"], errors="coerce")
    stp["Status"] = stp["RentStatName"].astype("string").str.strip()
    stp["Latitude"] = pd.to_numeric(stp["lat"], errors="coerce")
    stp["Longitude"] = pd.to_numeric(stp["lng"], errors="coerce")
    stp = stp.merge(
        master.rename(
            columns={
                "Nama SPBU": "Nama",
                "Kota/Kabupaten": "Kota/Kab",
            }
        ),
        on="No SPBU",
        how="left",
    )
    stp["Nama"] = stp["Nama"].fillna("")
    stp["Region"] = stp["Region"].fillna("Tidak diketahui")
    stp["Provinsi"] = stp["Provinsi"].fillna("Tidak diketahui")
    stp["Kota/Kab"] = stp["Kota/Kab"].fillna("Tidak diketahui")

    stp_unique = (
        stp.sort_values("IdAgentLand_PK", kind="stable")
        .drop_duplicates("Kode Lahan", keep="last")
    )

    # 1a: placeholder agar pivot menampilkan nilai 0.
    rec.append({
        "No": "1a", "Pemeriksaan": "Kode lahan kosong",
        "Basis Data": "stp_Bright_List_Lahan.xlsx",
        "Label": "1a | Kode lahan kosong | stp_Bright_List_Lahan.xlsx",
        "Tipe Hitungan": "Jumlah Baris", "ID Record": "",
        "No SPBU": "", "Kode Lahan": "", "Nama SPBU/Tenant": "",
        "Region": "", "Provinsi": "", "Kota/Kab": "",
        "Status": "", "Harga Sewa (Rp)": "", "Latitude": "", "Longitude": "",
        "Keterangan": "Tidak ada baris dengan LandCode kosong.",
    })

    # 2a: harga > 0 dan < 1000.
    harga_stp = stp[(stp["Harga"] > 0) & (stp["Harga"] < 1000)].copy()
    rec += _rows(
        harga_stp, "2a", "Harga sewa > 0 dan < Rp1.000",
        "stp_Bright_List_Lahan.xlsx (RentalPrice)", "Jumlah Baris",
    )
    harga_stp_u = stp_unique[
        (stp_unique["Harga"] > 0) & (stp_unique["Harga"] < 1000)
    ].copy()
    rec += _rows(
        harga_stp_u, "2a", "Harga sewa > 0 dan < Rp1.000",
        "stp_Bright_List_Lahan.xlsx (RentalPrice)", "Lahan Unik",
        id_col="Kode Lahan",
    )

    # --- AgentLand --------------------------------------------------------
    agent = pd.read_excel(AGENT, engine="xlrd")
    agent["Kode Lahan"] = nid(agent["LandCode"])
    agent["No SPBU"] = nid(agent["NomorAgen"])
    agent["Harga"] = pd.to_numeric(agent["Harga"], errors="coerce")
    agent["Status"] = agent["StatusApprovalId"].astype("string")
    agent["Nama"] = agent["NamaSPBU"].fillna(agent["NamaTenant"]).fillna("")
    agent = agent.merge(
        master.rename(
            columns={
                "Nama SPBU": "Nama_master",
                "Kota/Kabupaten": "Kota/Kab",
            }
        ),
        on="No SPBU",
        how="left",
    )
    agent["Latitude"] = pd.to_numeric(agent["Latitude_master"], errors="coerce")
    agent["Longitude"] = pd.to_numeric(agent["Longitude_master"], errors="coerce")
    agent["Nama"] = agent["Nama"].where(agent["Nama"].astype(str).str.strip() != "", agent["Nama_master"].fillna(""))
    agent["Region"] = agent["Region"].fillna("Tidak diketahui")
    agent["Provinsi"] = agent["Provinsi"].fillna("Tidak diketahui")
    agent["Kota/Kab"] = agent["Kota/Kab"].fillna("Tidak diketahui")
    agent["IdAgentLand_PK"] = pd.to_numeric(agent["IdAgentLand_PK"], errors="coerce")
    agent_unique = (
        agent.loc[agent["Kode Lahan"].notna()]
        .sort_values("IdAgentLand_PK", kind="stable")
        .drop_duplicates("Kode Lahan", keep="last")
    )

    # 1b: LandCode kosong.
    rec += _rows(
        agent[agent["LandCode"].isna()].copy(),
        "1b", "Kode lahan kosong", "AgentLand.xls", "Jumlah Baris",
    )

    # 2b: harga > 0 dan < 1000.
    harga_agent = agent[(agent["Harga"] > 0) & (agent["Harga"] < 1000)].copy()
    rec += _rows(
        harga_agent, "2b", "Harga sewa > 0 dan < Rp1.000",
        "AgentLand.xls (Harga)", "Jumlah Baris",
    )
    harga_agent_u = agent_unique[
        (agent_unique["Harga"] > 0) & (agent_unique["Harga"] < 1000)
    ].copy()
    rec += _rows(
        harga_agent_u, "2b", "Harga sewa > 0 dan < Rp1.000",
        "AgentLand.xls (Harga)", "Lahan Unik", id_col="Kode Lahan",
    )

    # 3/3a/3b/3c: lahan tidak aktif = StatusApprovalId != 2.
    tidak_aktif = agent[pd.to_numeric(agent["Status"], errors="coerce") != 2].copy()
    rec += _rows(
        tidak_aktif, "3", "Lahan tidak aktif (StatusApprovalId ≠ 2)",
        "AgentLand.xls", "Jumlah Baris",
    )
    tidak_aktif_u = agent_unique[
        pd.to_numeric(agent_unique["Status"], errors="coerce") != 2
    ].copy()
    rec += _rows(
        tidak_aktif_u, "3", "Lahan tidak aktif (StatusApprovalId ≠ 2)",
        "AgentLand.xls", "Lahan Unik", id_col="Kode Lahan",
    )
    for kode in ("1", "3", "4"):
        label_no = {"1": "3a", "3": "3b", "4": "3c"}[kode]
        rows_raw = agent[pd.to_numeric(agent["Status"], errors="coerce").eq(int(kode))]
        rec += _rows(
            rows_raw, label_no, f"- StatusApprovalId = {kode}",
            "AgentLand.xls", "Jumlah Baris",
        )
        rows_u = agent_unique[
            pd.to_numeric(agent_unique["Status"], errors="coerce").eq(int(kode))
        ]
        rec += _rows(
            rows_u, label_no, f"- StatusApprovalId = {kode}",
            "AgentLand.xls", "Lahan Unik", id_col="Kode Lahan",
        )

    # --- SPBU NFR --------------------------------------------------------
    spbu = pd.read_excel(SPBU_NFR, dtype={"AgentNo": str})
    spbu["AgentNo"] = nid(spbu["AgentNo"])
    spbu["Region"] = spbu["RegionName"].map(REGION_LABEL).fillna(spbu["RegionName"])
    spbu["Provinsi"] = spbu["ProvinceName"].map(normalisasi_provinsi)
    spbu["Kota/Kab"] = spbu["RegencyName"].map(normalisasi_kota)
    lat = pd.to_numeric(spbu["lat"], errors="coerce")
    lng = pd.to_numeric(spbu["lng"], errors="coerce")
    spbu["Valid"] = ~(
        lat.isna() | lng.isna() | lat.eq(0) | lng.eq(0)
        | lat.lt(-12) | lat.gt(7) | lng.lt(94) | lng.gt(142)
    )
    land_ids = set(stp["No SPBU"].dropna().astype(str))
    spbu["Di Brightspace"] = spbu["AgentNo"].isin(land_ids)

    def spbu_rows(frame: pd.DataFrame):
        frame = frame.copy()
        frame["No SPBU"] = frame["AgentNo"]
        frame["Kode Lahan"] = ""
        frame["Nama"] = frame["AgentName"].fillna("")
        frame["Status"] = frame["TypeAgentName"].fillna("")
        frame["Harga"] = ""
        frame["Latitude"] = frame["lat"]
        frame["Longitude"] = frame["lng"]
        return frame

    rec += _rows(
        spbu_rows(spbu), "4", "Total SPBU di SPBU_NFR.xlsx",
        "SPBU_NFR.xlsx", "Jumlah SPBU", id_col="AgentNo",
    )
    rec += _rows(
        spbu_rows(spbu[spbu["Valid"]]), "4a", "SPBU punya lat/lot valid",
        "SPBU_NFR.xlsx", "Jumlah SPBU", id_col="AgentNo",
    )
    rec += _rows(
        spbu_rows(spbu[~spbu["Valid"]]), "4b", "SPBU tanpa lat/lot valid",
        "SPBU_NFR.xlsx", "Jumlah SPBU", id_col="AgentNo",
    )
    rec += _rows(
        spbu_rows(spbu[spbu["Di Brightspace"]]), "4c", "SPBU sudah ada di Brightspace",
        "SPBU_NFR.xlsx vs stp_Bright_List_Lahan", "Jumlah SPBU", id_col="AgentNo",
    )
    rec += _rows(
        spbu_rows(spbu[~spbu["Di Brightspace"]]), "4d", "SPBU belum ada di Brightspace",
        "SPBU_NFR.xlsx vs stp_Bright_List_Lahan", "Jumlah SPBU", id_col="AgentNo",
    )

    return pd.DataFrame(rec)


def write_workbook(df: pd.DataFrame, output: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Sumber Pivot"

    headers = list(df.columns)
    for col, name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r, row in enumerate(df.itertuples(index=False), start=2):
        for c, value in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=None if pd.isna(value) else value)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:Q{len(df)+1}"
    widths = {"A": 8, "B": 34, "C": 40, "D": 70, "E": 16, "F": 24, "G": 12,
              "H": 20, "I": 30, "J": 16, "K": 20, "L": 20, "M": 18, "N": 16,
              "O": 12, "P": 12, "Q": 30}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    ws_p = wb.create_sheet("Cek Data", 0)
    ws_p["A1"] = "SPBU YANG TIDAK DITAMPILKAN DI BRIGHTSPACE"
    ws_p["A1"].font = Font(bold=True, size=14, color="1F4E78")
    ws_p["A2"] = "Klik 2x pada angka atau Grand Total untuk membuka sheet detail data."
    ws_p["A2"].font = Font(italic=True, size=9, color="595959")

    ws_c = wb.create_sheet("Cara Pakai", 1)
    ws_c.column_dimensions["A"].width = 110
    lines = [
        ("CARA PAKAI", True),
        ("", False),
        ("1. Sheet 'Cek Data' berisi PivotTable ringkasan poin 1-4.", False),
        ("2. Klik 2x pada angka di kolom Jumlah Baris / Lahan Unik / Jumlah SPBU.", False),
        ("3. Excel otomatis membuka sheet baru berisi list data untuk angka tersebut.", False),
        ("4. Klik 2x pada Grand Total untuk melihat seluruh data pada baris tersebut.", False),
        ("5. Jika data sumber berubah: klik kanan PivotTable > Refresh.", False),
        ("Catatan: baris 1a bernilai 0, sehingga sel pivot tampil kosong (tidak ada data).", False),
        ("", False),
        ("Sumber: stp_Bright_List_Lahan.xlsx, AgentLand.xls, SPBU_NFR.xlsx.", False),
    ]
    for i, (text, bold) in enumerate(lines, start=1):
        ws_c.cell(row=i, column=1, value=text).font = Font(bold=bold, size=12 if bold else 10)

    wb.save(output)
    return output


def make_pivot(path: Path) -> None:
    xl = win32com.client.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    try:
        wb = xl.Workbooks.Open(str(path))
        ws_src = wb.Worksheets("Sumber Pivot")
        last_row = ws_src.Cells(ws_src.Rows.Count, 1).End(-4162).Row  # xlUp
        source = f"'Sumber Pivot'!A1:Q{last_row}"
        cache = wb.PivotCaches().Create(SourceType=1, SourceData=source)
        ws_piv = wb.Worksheets("Cek Data")
        pt = cache.CreatePivotTable(
            TableDestination=ws_piv.Range("A4"), TableName="PivotCekData"
        )
        pt.PivotFields("Label").Orientation = 1  # xlRowField
        pt.PivotFields("Tipe Hitungan").Orientation = 2  # xlColumnField
        pt.AddDataField(pt.PivotFields("ID Record"), "Jumlah", -4112)  # xlCount
        pt.RowAxisLayout(1)  # tabular
        pt.ColumnGrand = False
        pt.RowGrand = False
        pt.ShowTableStyleRowStripes = True
        pt.TableStyle2 = "PivotStyleMedium9"
        pt.PivotFields("Label").Subtotals = [False] * 12
        # Urutan kolom.
        for pos, name in enumerate(
            ["Jumlah Baris", "Lahan Unik", "Jumlah SPBU"], start=1
        ):
            try:
                pt.PivotFields("Tipe Hitungan").PivotItems(name).Position = pos
            except Exception:
                pass
        # Lebar dan format.
        ws_piv.Columns("A").ColumnWidth = 72
        ws_piv.Columns("B:E").ColumnWidth = 15
        pt.TableRange2.WrapText = True
        pt.TableRange2.VerticalAlignment = -4160  # xlTop
        pt.TableRange2.NumberFormat = "#,##0"
        ws_src.Visible = 0  # xlSheetHidden
        wb.SaveAs(str(path), FileFormat=51)  # xlOpenXMLWorkbook
        wb.Close(SaveChanges=False)
    finally:
        xl.Quit()


def main() -> None:
    df = build_source()
    write_workbook(df, OUTPUT)
    make_pivot(OUTPUT)
    print(f"Output: {OUTPUT}")
    print(f"Baris sumber pivot: {len(df):,}")


if __name__ == "__main__":
    main()
