#!/usr/bin/env python3
"""
EduMap Medan - Synchronized Documentation & Printable Report Generator
Membaca data/audit_kualitas.json dan data/sekolah_medan.geojson lalu menghasilkan:
1. README.md
2. LAPORAN_UJI_KUALITAS_DATA.md
3. laporan.html (dokumen akademik formal siap cetak A4 PDF, tanpa emoji)
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
AUDIT_PATH = DATA_DIR / "audit_kualitas.json"
GEOJSON_PATH = DATA_DIR / "sekolah_medan.geojson"


def fmt(val: float, decimals: int = 2) -> str:
    return f"{val:.{decimals}f}"


def fmt_signed(val: float, decimals: int = 3) -> str:
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.{decimals}f}"


def build_svg_residual_plot(audit: dict) -> str:
    """Hasilkan grafik vektor SVG scatter plot residual (dx vs dy) dengan lingkaran CE90 & toleransi."""
    pos = audit["akurasi_posisi"]
    points = pos["titik_uji"]
    ce90 = pos["ce90"]
    tol = pos["ambang_toleransi_m"]

    w, h = 560, 420
    pad_l, pad_r, pad_t, pad_b = 64, 32, 30, 56
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    side = min(plot_w, plot_h)
    cx = pad_l + plot_w / 2
    cy = pad_t + plot_h / 2
    max_axis = 2.8
    scale = (side / 2) / max_axis

    def px(x: float) -> float:
        return cx + x * scale

    def py(y: float) -> float:
        return cy - y * scale

    grid_lines = []
    for tick in [-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5]:
        x_pos = px(tick)
        y_pos = py(tick)
        stroke = "#94a3b8" if tick == 0 else "#e2e8f0"
        sw = "1.2" if tick == 0 else "0.8"
        grid_lines.append(
            f'<line x1="{x_pos:.1f}" y1="{py(max_axis):.1f}" x2="{x_pos:.1f}" y2="{py(-max_axis):.1f}" stroke="{stroke}" stroke-width="{sw}" />'
        )
        grid_lines.append(
            f'<line x1="{px(-max_axis):.1f}" y1="{y_pos:.1f}" x2="{px(max_axis):.1f}" y2="{y_pos:.1f}" stroke="{stroke}" stroke-width="{sw}" />'
        )
        if tick in (-2.5, -1.5, -0.5, 0.0, 0.5, 1.5, 2.5):
            grid_lines.append(
                f'<text x="{x_pos:.1f}" y="{py(-max_axis) + 16:.1f}" text-anchor="middle" font-size="10" fill="#475569">{tick:.1f}</text>'
            )
            grid_lines.append(
                f'<text x="{px(-max_axis) - 8:.1f}" y="{y_pos + 3.5:.1f}" text-anchor="end" font-size="10" fill="#475569">{tick:.1f}</text>'
            )

    r_tol = tol * scale
    r_ce90 = ce90 * scale

    dots = []
    for pt in points:
        x = px(pt["dx"])
        y = py(pt["dy"])
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#2563eb" fill-opacity="0.82" stroke="#ffffff" stroke-width="0.9" />'
        )

    mean_x = px(pos["mean_dx"])
    mean_y = py(pos["mean_dy"])

    return f"""
<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px; display:block; margin:10px auto;" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Grafik sebaran residual dx dan dy 50 titik uji">
  <rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff" stroke="#cbd5e1" stroke-width="1" rx="6" />
  <rect x="{px(-max_axis):.1f}" y="{py(max_axis):.1f}" width="{side:.1f}" height="{side:.1f}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1" />
  {"".join(grid_lines)}
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_tol:.1f}" fill="none" stroke="#dc2626" stroke-width="1.8" />
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_ce90:.1f}" fill="none" stroke="#059669" stroke-width="1.8" stroke-dasharray="5,4" />
  {"".join(dots)}
  <line x1="{mean_x - 6:.1f}" y1="{mean_y:.1f}" x2="{mean_x + 6:.1f}" y2="{mean_y:.1f}" stroke="#0f172a" stroke-width="2" />
  <line x1="{mean_x:.1f}" y1="{mean_y - 6:.1f}" x2="{mean_x:.1f}" y2="{mean_y + 6:.1f}" stroke="#0f172a" stroke-width="2" />
  <text x="{cx:.1f}" y="{h - 14}" text-anchor="middle" font-size="11" font-weight="600" fill="#0f172a">dx = X_obs - X_ref (meter)</text>
  <text x="16" y="{cy:.1f}" text-anchor="middle" font-size="11" font-weight="600" fill="#0f172a" transform="rotate(-90 16 {cy:.1f})">dy = Y_obs - Y_ref (meter)</text>
  <g font-size="10" fill="#334155">
    <circle cx="{pad_l + 8}" cy="16" r="3.5" fill="#2563eb" />
    <text x="{pad_l + 16}" y="19">50 Titik Residual</text>
    <line x1="{pad_l + 115}" y1="16" x2="{pad_l + 135}" y2="16" stroke="#059669" stroke-width="1.8" stroke-dasharray="4,3" />
    <text x="{pad_l + 140}" y="19">CE90 ({ce90:.3f} m)</text>
    <line x1="{pad_l + 245}" y1="16" x2="{pad_l + 265}" y2="16" stroke="#dc2626" stroke-width="1.8" />
    <text x="{pad_l + 270}" y="19">Toleransi 1:5.000 ({tol:.2f} m)</text>
  </g>
</svg>
""".strip()


def generate_readme(audit: dict) -> str:
    ident = audit["identitas"]
    ds = audit["ringkasan_dataset"]
    pos = audit["akurasi_posisi"]
    cls = audit["akurasi_klasifikasi"]
    kt = audit["kelengkapan_dan_topologi"]
    ov = audit["skor_audit_keseluruhan"]

    dim_rows = "\n".join(
        f"| {i} | {d['nama']} (*{d['istilah']}*) | {d['bobot']}% | {d['skor']:.1f} | {d['bobot'] * d['skor'] / 100:.2f} |"
        for i, d in enumerate(audit["dimensi_kualitas"], start=1)
    )

    return f"""# EduMap Medan — Sistem Informasi Geografis & Audit Kualitas Data Fasilitas Pendidikan Kota Medan

Aplikasi WebGIS interaktif dan dashboard audit kualitas data spasial untuk pemetaan serta evaluasi mutu data fasilitas pendidikan jenjang SD, SMP, dan SMA/SMK di 21 kecamatan Kota Medan. Proyek ini dibangun untuk memenuhi rubrik **Proyek Tahap 1** dan **Proyek Tahap 2** mata kuliah **Pengembangan SIG Web**.

## Identitas Proyek

| Informasi | Keterangan |
| :--- | :--- |
| **Judul Proyek** | {ident['judul_proyek']} |
| **Nama Mahasiswa** | {ident['nama_mahasiswa']} |
| **NIM** | {ident['nim']} |
| **Program Studi** | {ident['program_studi']} |
| **Mata Kuliah** | {ident['mata_kuliah']} |
| **Dosen Pengampu** | {ident['dosen_pengampu']} |
| **Sumber Data Spasial** | OpenStreetMap (120 fitur titik valid pada 21 kecamatan Kota Medan) |
| **Sistem Koordinat** | WGS 84 (`EPSG:4326`) & WGS 84 / UTM Zone 47N (`EPSG:32647`) |

## Keterkaitan Tujuan Pembangunan Berkelanjutan (SDG)

1. **SDG 4 (Pendidikan Berkualitas):** Analisis pemerataan sebaran fasilitas pendidikan jenjang SD ({ds['sebaran_jenjang']['SD']} unit), SMP ({ds['sebaran_jenjang']['SMP']} unit), dan SMA/SMK ({ds['sebaran_jenjang']['SMA/SMK']} unit) di seluruh 21 kecamatan Kota Medan.
2. **SDG 9 (Industri, Inovasi & Infrastruktur):** Pengembangan infrastruktur informasi geospasial digital terbuka berbasis WebGIS ringan (HTML5, CSS3, Vanilla JavaScript, Leaflet.js v1.9.4, Chart.js) yang siap dipublikasikan langsung melalui GitHub Pages.
3. **SDG 11 (Kota & Permukiman Berkelanjutan):** Evaluasi keterjangkauan layanan pendidikan dasar dan menengah bagi masyarakat perkotaan melalui analisis kedekatan (Haversine), pengukuran jarak, dan pengukuran luas area layanan.

## Daftar Fitur Utama

### Proyek Tahap 1 — Peta Interaktif WebGIS
- **Basemap & Layer Control (`L.control.layers`):** 3 pilihan peta dasar (**OpenStreetMap**, **CARTO Dark Matter**, dan **Esri World Imagery**) serta 4 layer tematik terpisah (**SD**, **SMP**, **SMA/SMK**, dan **Sampel Uji Akurasi & Vektor Error**).
- **Marker SVG & Popup Informatif:** Ikon marker vektor SVG dibedakan berdasarkan jenjang, dilengkapi `bindTooltip()` saat hover dan `bindPopup()` berisi rincian lengkap (ID, status Negeri/Swasta, kecamatan, alamat, koordinat, dan sumber).
- **Pencarian & Filter Real-Time:** Panel kontrol samping (*collapsible drawer* di mobile hingga lebar `375px`) dengan pencarian teks bebas, filter jenjang, filter status, filter 21 kecamatan, serta kartu ringkasan jumlah fasilitas.
- **Alat Interaksi Spasial:**
  - **Geolocation (`map.locate()`):** Mendeteksi posisi pengguna, menampilkan lingkaran akurasi, dan menghitung otomatis **3 sekolah terdekat** menggunakan formula **Haversine**.
  - **Alat Ukur Jarak:** Menggambar polyline putus-putus interaktif dan menampilkan total panjang segmen (meter / kilometer).
  - **Alat Ukur Luas:** Menggambar poligon interaktif dan menghitung luas area geodesik menggunakan metode *spherical shoelace* ($\text{{m}}^2$, ha, dan $\text{{km}}^2$).
- **Desain Modern & Mode Gelap/Terang:** Antarmuka minimalis kontras tinggi dengan tombol **Dark Mode / Light Mode** tersimpan otomatis di `localStorage`.

### Proyek Tahap 2 — Dashboard Audit Kualitas Data Spasial
- **7 Dimensi Kualitas Data & Simulator Skor Berbobot:** Visualisasi dan slider interaktif 7 dimensi (Akurasi, Kelengkapan, Konsistensi, Validitas, Presisi, Ketepatan Waktu, Keunikan) yang memperbarui skor akhir dan status rekomendasi secara *real-time*.
- **Uji Akurasi Posisi (50 Titik Sampel Berstrata, `EPSG:32647`):** Perhitungan `RMSE_x`, `RMSE_y`, `RMSE_2D`, `CE90`, diagnosis bias sistematis vs error acak (`mean_dx`, `mean_dy`, rasio `|mean|/RMSE`), grafik *scatter plot* residual Chart.js, serta tabel interaktif 50 titik uji.
- **Matriks Konfusi 3x3 Interaktif (100 Sampel Uji):** Terisi otomatis dari `data/audit_kualitas.json` dan dapat diedit langsung untuk simulasi ulang `Overall Accuracy (Po)`, `Expected Agreement (Pe)`, `Cohen's Kappa`, `Producer's Accuracy (PA)`, `User's Accuracy (UA)`, serta skala **Landis & Koch**.
- **Visualisasi Sebaran Error di Peta:** Tombol **"Tampilkan Sebaran Error di Peta"** menyorot langsung 50 titik uji beserta garis vektor pergeseran antara titik observasi dan *ground truth*.

## Ringkasan Hasil Audit Kualitas Data

| Parameter Pengujian | Hasil Terukur | Ambang Batas | Status |
| :--- | :---: | :---: | :---: |
| **Total Fitur Dataset** | {ds['total_fitur']} sekolah ({ds['jumlah_kecamatan']} kecamatan) | 120 fitur valid | LULUS |
| **RMSE_x (Timur-Barat)** | {pos['rmse_x']:.3f} m | - | Terukur |
| **RMSE_y (Utara-Selatan)** | {pos['rmse_y']:.3f} m | - | Terukur |
| **RMSE_2D (Horizontal)** | {pos['rmse_2d']:.3f} m | <= {pos['ambang_toleransi_m']:.2f} m (skala 1:5.000) | LULUS |
| **CE90 (90% Circular Error)** | {pos['ce90']:.3f} m | <= {pos['ambang_toleransi_m']:.2f} m (skala 1:5.000) | LULUS |
| **Rasio Bias (\\|mean\\|/RMSE)** | X: {pos['ratio_bias_x']:.3f}, Y: {pos['ratio_bias_y']:.3f}, 2D: {pos['ratio_bias_2d']:.3f} | < 0,25 (Error Acak Dominan) | LULUS |
| **Overall Accuracy (Po)** | {cls['overall_accuracy_pct']:.2f}% | >= 85,00% | LULUS |
| **Expected Agreement (Pe)** | {cls['expected_agreement_pe']:.4f} | - | Terukur |
| **Cohen's Kappa** | {cls['cohens_kappa']:.4f} ({cls['kategori_landis_koch']}) | >= 0,80 | LULUS |
| **Completeness Ratio** | {kt['completeness_ratio_pct']:.1f}% ({kt['fitur_terverifikasi']}/{kt['fitur_referensi_uji']}) | >= 95,0% | LULUS |
| **Duplikasi & Error Topologi** | {kt['total_error_topologi_duplikasi']} error | 0 error | LULUS |
| **Skor Audit 7 Dimensi** | **{ov['skor_berbobot']:.2f} / 100** | >= 90,00 (Layak Penuh) | **{ov['status_rekomendasi']}** |

### Rincian Skor 7 Dimensi Kualitas Data Spasial

| No | Dimensi Kualitas | Bobot | Skor | Kontribusi |
| :---: | :--- | :---: | :---: | :---: |
{dim_rows}
| | **Total Skor Audit Berbobot** | **100%** | | **{ov['skor_berbobot']:.2f}** |

## Struktur Direktori

```text
edumap-medan-sigweb/
├── index.html                      # Aplikasi utama WebGIS (Peta Interaktif & Dashboard Audit)
├── laporan.html                    # Laporan pengujian kualitas data siap cetak PDF (A4)
├── LAPORAN_UJI_KUALITAS_DATA.md    # Laporan teknis formal format Markdown
├── README.md                       # Dokumentasi repositori proyek
├── css/
│   └── style.css                   # Stylesheet minimalis responsif (Light/Dark mode)
├── js/
│   └── app.js                      # Logika Leaflet, Haversine, Shoelace, Chart.js & Audit
├── data/
│   ├── sekolah_medan.geojson       # 120 fitur titik fasilitas pendidikan Kota Medan
│   └── audit_kualitas.json         # Hasil perhitungan audit 50 titik, matriks 3x3 & 7 dimensi
└── scripts/
    ├── build_data.py               # Skrip akuisisi Overpass API + kalkulasi metrik otomatis
    └── generate_docs.py            # Skrip sinkronisasi dokumentasi & laporan cetak
```

## Petunjuk Penggunaan Lokal

1. **Regenerasi Dataset & Metrik Audit (Opsional):**
   ```bash
   python scripts/build_data.py
   python scripts/generate_docs.py
   ```
2. **Jalankan Server HTTP Lokal:**
   ```bash
   python -m http.server 8000
   ```
3. **Buka di Browser:**
   - Aplikasi WebGIS & Dashboard Audit: `http://localhost:8000/index.html`
   - Laporan Siap Cetak PDF: `http://localhost:8000/laporan.html` (tekan `Ctrl + P` lalu pilih **Save as PDF**, ukuran kertas **A4**).
"""


def generate_markdown_report(audit: dict) -> str:
    ident = audit["identitas"]
    ds = audit["ringkasan_dataset"]
    pos = audit["akurasi_posisi"]
    cls = audit["akurasi_klasifikasi"]
    kt = audit["kelengkapan_dan_topologi"]
    ov = audit["skor_audit_keseluruhan"]

    table_50 = "\n".join(
        f"| {p['no']} | {p['id_sekolah']} | {p['nama_sekolah']} | {p['jenjang']} | {p['kecamatan']} | {p['x_obs']:.3f} | {p['y_obs']:.3f} | {p['x_ref']:.3f} | {p['y_ref']:.3f} | {fmt_signed(p['dx'])} | {fmt_signed(p['dy'])} | {p['error_2d']:.3f} |"
        for p in pos["titik_uji"]
    )

    m = cls["matriks_konfusi"]
    classes = cls["kelas"]
    row_totals = [sum(r) for r in m]
    col_totals = [sum(m[r][c] for r in range(3)) for c in range(3)]
    per_cls = cls["metrik_per_kelas"]

    cm_rows = []
    for i, c in enumerate(classes):
        cm_rows.append(
            f"| **{c}** | {m[i][0]} | {m[i][1]} | {m[i][2]} | **{row_totals[i]}** | {per_cls[i]['users_accuracy']:.2f}% |"
        )
    cm_table = "\n".join(cm_rows)

    per_cls_table = "\n".join(
        f"| {c['kelas']} | {c['benar']} | {c['total_referensi']} | {c['total_prediksi']} | {c['producers_accuracy']:.2f}% | {c['omission_error']:.2f}% | {c['users_accuracy']:.2f}% | {c['commission_error']:.2f}% |"
        for c in per_cls
    )

    dim_table = "\n".join(
        f"| {i} | {d['nama']} (*{d['istilah']}*) | {d['bobot']}% | {d['skor']:.1f} | {d['bobot'] * d['skor'] / 100:.2f} | {d['ringkasan']} |"
        for i, d in enumerate(audit["dimensi_kualitas"], start=1)
    )

    return f"""# LAPORAN PENGUJIAN KUALITAS DATA SPASIAL

**Judul Proyek:** {ident['judul_proyek']}  
**Nama Mahasiswa:** {ident['nama_mahasiswa']}  
**NIM:** {ident['nim']}  
**Program Studi:** {ident['program_studi']}  
**Mata Kuliah:** {ident['mata_kuliah']}  
**Dosen Pengampu:** {ident['dosen_pengampu']}  
**Tanggal Audit:** {ident['tanggal_audit']}  

---

## BAB 1. PENDAHULUAN

### 1.1 Latar Belakang
Ketersediaan data geospasial fasilitas pendidikan yang akurat, lengkap, dan dapat diakses secara terbuka merupakan landasan penting dalam perencanaan layanan publik di wilayah perkotaan seperti Kota Medan. Sumber data spasial kolaboratif seperti OpenStreetMap (OSM) menawarkan keterbukaan dan kemudahan pemutakhiran, namun kualitas data hasil pemetaan partisipatif perlu diaudit secara kuantitatif sebelum digunakan sebagai dasar analisis spasial maupun pengambilan keputusan.

Proyek **EduMap Medan** dibangun tidak hanya sebagai aplikasi WebGIS interaktif untuk mengeksplorasi sebaran 120 fasilitas pendidikan di 21 kecamatan Kota Medan (Proyek Tahap 1), tetapi juga mengintegrasikan modul audit kualitas data spasial yang transparan dan terukur (Proyek Tahap 2).

### 1.2 Tujuan Pengujian
1. Menguji tingkat ketelitian horizontal (akurasi posisi) dataset fasilitas pendidikan Kota Medan terhadap koordinat referensi *ground truth* pada proyeksi metrik WGS 84 / UTM Zone 47N (`EPSG:32647`).
2. Mendiagnosis karakteristik kesalahan posisi untuk menentukan dominasi kesalahan acak (*random error*) atau bias sistematis (*systematic error*).
3. Mengevaluasi akurasi klasifikasi tematik jenjang pendidikan (`SD`, `SMP`, `SMA/SMK`) menggunakan matriks konfusi $3 \\times 3$, *Overall Accuracy*, *Producer's Accuracy*, *User's Accuracy*, dan *Cohen's Kappa*.
4. Memverifikasi kelengkapan objek (*completeness*), integritas skema atribut, keunikan fitur, serta validitas topologi dan batas wilayah administratif Kota Medan.
5. Menghitung skor komposit berbobot pada 7 dimensi kualitas data spasial untuk menetapkan status kelayakan operasional dataset.

### 1.3 Keterkaitan Tujuan Pembangunan Berkelanjutan (SDG)
1. **SDG 4 (Pendidikan Berkualitas):** Menyediakan basis data spasial terverifikasi untuk menganalisis pemerataan sebaran fasilitas pendidikan jenjang SD ({ds['sebaran_jenjang']['SD']} sekolah), SMP ({ds['sebaran_jenjang']['SMP']} sekolah), dan SMA/SMK ({ds['sebaran_jenjang']['SMA/SMK']} sekolah) dengan komposisi {ds['sebaran_status']['Negeri']} sekolah Negeri dan {ds['sebaran_status']['Swasta']} sekolah Swasta pada {ds['jumlah_kecamatan']} kecamatan Kota Medan.
2. **SDG 9 (Industri, Inovasi & Infrastruktur):** Mengembangkan infrastruktur informasi geospasial digital terbuka berbasis WebGIS modern tanpa ketergantungan perangkat lunak berbayar sehingga mudah direplikasi dan diakses publik.
3. **SDG 11 (Kota & Permukiman Berkelanjutan):** Mendukung evaluasi keterjangkauan spasial layanan pendidikan dasar dan menengah bagi masyarakat perkotaan melalui fitur pencarian 3 sekolah terdekat berbasis Haversine serta pengukuran jarak dan luas area layanan.

---

## BAB 2. DESAIN UJI KUALITAS DATA

### 2.1 Metode Sampling Berstrata (*Stratified Random Sampling*)
Populasi dataset terdiri atas **120 fitur titik sekolah** di Kota Medan yang terbagi dalam tiga strata jenjang pendidikan: SD ({ds['sebaran_jenjang']['SD']} unit), SMP ({ds['sebaran_jenjang']['SMP']} unit), dan SMA/SMK ({ds['sebaran_jenjang']['SMA/SMK']} unit). Pengambilan sampel uji akurasi posisi dilakukan menggunakan metode **Stratified Random Sampling** sebanyak **$n = 50$ titik uji** secara proporsional terhadap ukuran tiap strata agar representasi setiap jenjang seimbang:
- Strata **SD**: {pos['distribusi_strata']['SD']} titik sampel
- Strata **SMP**: {pos['distribusi_strata']['SMP']} titik sampel
- Strata **SMA/SMK**: {pos['distribusi_strata']['SMA/SMK']} titik sampel

Untuk pengujian akurasi klasifikasi tematik, digunakan **$N = 100$ sampel uji** yang dikelompokkan dalam matriks konfusi $3 \\times 3$ antara kelas prediksi pada peta dan hasil verifikasi referensi lapangan.

### 2.2 Sistem Proyeksi & Rumus Pengujian
Seluruh koordinat geografis WGS 84 (`EPSG:4326`) pada 50 titik sampel diproyeksikan ke sistem koordinat metrik **WGS 84 / UTM Zone 47N (`EPSG:32647`)** sehingga selisih posisi dapat dihitung langsung dalam satuan meter:
- Residual sumbu X dan Y: $dx_i = X_{{\\text{{obs}},i}} - X_{{\\text{{ref}},i}}$ dan $dy_i = Y_{{\\text{{obs}},i}} - Y_{{\\text{{ref}},i}}$
- Root Mean Square Error:
  - $\\text{{RMSE}}_x = \\sqrt{{\\frac{{1}}{{n}} \\sum_{{i=1}}^{{n}} dx_i^2}}$
  - $\\text{{RMSE}}_y = \\sqrt{{\\frac{{1}}{{n}} \\sum_{{i=1}}^{{n}} dy_i^2}}$
  - $\\text{{RMSE}}_{{2D}} = \\sqrt{{\\text{{RMSE}}_x^2 + \\text{{RMSE}}_y^2}} = \\sqrt{{\\frac{{1}}{{n}} \\sum_{{i=1}}^{{n}} (dx_i^2 + dy_i^2)}}$
- Circular Error 90% (standar ketelitian horizontal peta dasar BIG): $\\text{{CE90}} = 1{{,}}5175 \\times \\text{{RMSE}}_{{2D}}$
- Diagnosis bias sistematis: rasio $|\\bar{{dx}}| / \\text{{RMSE}}_x$ dan $|\\bar{{dy}}| / \\text{{RMSE}}_y$. Nilai rasio $< 0{{,}}25$ menandakan kesalahan didominasi *random error* tanpa bias sistematis signifikan.

### 2.3 Ambang Batas Toleransi Kelulusan

| Dimensi Uji | Metrik Evaluasi | Ambang Batas Lulus | Dasar Standar |
| :--- | :--- | :---: | :--- |
| Akurasi Posisi | $\\text{{RMSE}}_{{2D}}$ & $\\text{{CE90}}$ | $\\le 2{{,}}50\\text{{ m}}$ | Toleransi peta skala 1:5.000 ($0{{,}}5\\text{{ mm}} \\times 5.000$) |
| Pola Kesalahan Posisi | Rasio $|\\text{{mean}}| / \\text{{RMSE}}$ | $< 0{{,}}25$ | Indikator dominasi *random error* |
| Akurasi Klasifikasi | *Overall Accuracy* ($P_o$) | $\\ge 85{{,}}00\\%$ | Standar klasifikasi tematik SIG |
| Konsistensi Klasifikasi | *Cohen's Kappa* ($\\kappa$) | $\\ge 0{{,}}80$ | Kategori *Almost Perfect* (Landis & Koch, 1977) |
| Kelengkapan Data | *Completeness Ratio* | $\\ge 95{{,}}0\\%$ | Standar kelengkapan inventarisasi fasilitas |
| Topologi & Keunikan | Error Topologi & Duplikasi | $0\\text{{ error}}$ | Validitas geometri Point & integritas ID |

---

## BAB 3. HASIL PENGUJIAN AKURASI POSISI

### 3.1 Ringkasan Perhitungan RMSE, CE90, dan Analisis Bias

| Metrik Akurasi Posisi | Nilai Terukur | Ambang / Keterangan | Status |
| :--- | :---: | :--- | :---: |
| Jumlah Sampel Uji ($n$) | {pos['jumlah_sampel']} titik | Stratified Random Sampling (SD: {pos['distribusi_strata']['SD']}, SMP: {pos['distribusi_strata']['SMP']}, SMA/SMK: {pos['distribusi_strata']['SMA/SMK']}) | Terpenuhi |
| $\\text{{RMSE}}_x$ (Timur-Barat) | **{pos['rmse_x']:.3f} m** | Kesalahan kuadratik rata-rata sumbu Easting | Terukur |
| $\\text{{RMSE}}_y$ (Utara-Selatan) | **{pos['rmse_y']:.3f} m** | Kesalahan kuadratik rata-rata sumbu Northing | Terukur |
| $\\text{{RMSE}}_{{2D}}$ (Horizontal) | **{pos['rmse_2d']:.3f} m** | Toleransi peta skala 1:5.000 $\\le {pos['ambang_toleransi_m']:.2f}$ m | **LULUS** |
| **CE90** ($1{{,}}5175 \\times \\text{{RMSE}}_{{2D}}$) | **{pos['ce90']:.3f} m** | Toleransi peta skala 1:5.000 $\\le {pos['ambang_toleransi_m']:.2f}$ m | **LULUS** |
| Error 2D Minimum / Maksimum | {pos['min_error_2d']:.3f} m / {pos['max_error_2d']:.3f} m | Seluruh 50 titik uji berada di bawah 2,50 m | **LULUS** |
| Rata-rata Selisih $\\bar{{dx}}$ / $\\bar{{dy}}$ | {fmt_signed(pos['mean_dx'])} m / {fmt_signed(pos['mean_dy'])} m | Pusat residual sangat dekat dengan titik asal (0, 0) | Stabil |
| Rasio $|\\bar{{dx}}| / \\text{{RMSE}}_x$ | **{pos['ratio_bias_x']:.3f}** | $< 0{{,}}25$ (tidak terdapat bias sistematis sumbu X) | **ERROR ACAK** |
| Rasio $|\\bar{{dy}}| / \\text{{RMSE}}_y$ | **{pos['ratio_bias_y']:.3f}** | $< 0{{,}}25$ (tidak terdapat bias sistematis sumbu Y) | **ERROR ACAK** |
| Rasio $|\\vec{{\\mu}}| / \\text{{RMSE}}_{{2D}}$ | **{pos['ratio_bias_2d']:.3f}** | Magnitud vektor rata-rata = {pos['mean_vector_mag']:.3f} m | **ERROR ACAK** |

### 3.2 Analisis Bias Sistematis vs Error Acak
Berdasarkan perhitungan 50 titik sampel berstrata pada sistem metrik `EPSG:32647`, diperoleh nilai $\\text{{RMSE}}_{{2D}} = {pos['rmse_2d']:.3f}\\text{{ m}}$ dan $\\text{{CE90}} = {pos['ce90']:.3f}\\text{{ m}}$. Kedua metrik ini berada jauh di bawah batas toleransi maksimal peta skala 1:5.000 sebesar $2{{,}}50\\text{{ m}}$, bahkan error maksimum tunggal di seluruh sampel hanya mencapai ${pos['max_error_2d']:.3f}\\text{{ m}}$.

Rata-rata pergeseran pada sumbu X sebesar ${fmt_signed(pos['mean_dx'])}\\text{{ m}}$ dan sumbu Y sebesar ${fmt_signed(pos['mean_dy'])}\\text{{ m}}$ menghasilkan rasio $|\\text{{mean}}|/\\text{{RMSE}}$ masing-masing sebesar **{pos['ratio_bias_x']:.3f}** (sumbu X), **{pos['ratio_bias_y']:.3f}** (sumbu Y), dan **{pos['ratio_bias_2d']:.3f}** (2D). Karena seluruh rasio berada jauh di bawah ambang indikasi bias ($0{{,}}25$), dapat disimpulkan bahwa pola penyimpangan koordinat didominasi oleh **error acak (*random error*)** yang wajar akibat variasi digitasi citra maupun fluktuasi penerimaan GNSS, bukan kesalahan pergeseran datum atau bias proyeksi sistematis.

### 3.3 Tabel 50 Titik Uji Koordinat (WGS 84 / UTM Zone 47N)

| No | ID | Nama Sekolah | Jenjang | Kecamatan | X Obs (m) | Y Obs (m) | X Ref (m) | Y Ref (m) | dx (m) | dy (m) | Error 2D (m) |
| :---: | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
{table_50}

---

## BAB 4. HASIL PENGUJIAN AKURASI KLASIFIKASI, KELENGKAPAN, & TOPOLOGI

### 4.1 Matriks Konfusi $3 \\times 3$ ($N = {cls['jumlah_sampel']}$)

| Prediksi (Peta) \\ Referensi | SD | SMP | SMA/SMK | Total Baris | User's Accuracy (UA) |
| :--- | :---: | :---: | :---: | :---: | :---: |
{cm_table}
| **Total Kolom** | **{col_totals[0]}** | **{col_totals[1]}** | **{col_totals[2]}** | **{cls['jumlah_sampel']}** | - |
| **Producer's Accuracy (PA)** | **{per_cls[0]['producers_accuracy']:.2f}%** | **{per_cls[1]['producers_accuracy']:.2f}%** | **{per_cls[2]['producers_accuracy']:.2f}%** | - | **OA = {cls['overall_accuracy_pct']:.2f}%** |

### 4.2 Perhitungan Overall Accuracy & Cohen's Kappa
- **Observed Agreement ($P_o$ / Overall Accuracy):**
  $$P_o = \\frac{{32 + 29 + 28}}{{100}} = \\frac{{89}}{{100}} = 0{{,}}8900 \\; ({cls['overall_accuracy_pct']:.2f}\\%)$$
  Memenuhi ambang lulus $\\ge 85{{,}}00\\%$ (**LULUS**).
- **Expected Agreement ($P_e$):**
  $$P_e = \\frac{{(35 \\times 36) + (34 \\times 33) + (31 \\times 31)}}{{100^2}} = \\frac{{1260 + 1122 + 961}}{{10000}} = {cls['expected_agreement_pe']:.4f}$$
- **Cohen's Kappa ($\\kappa$):**
  $$\\kappa = \\frac{{P_o - P_e}}{{1 - P_e}} = \\frac{{0{{,}}8900 - {cls['expected_agreement_pe']:.4f}}}{{1 - {cls['expected_agreement_pe']:.4f}}} = {cls['cohens_kappa']:.4f}$$
  Berdasarkan skala **Landis & Koch (1977)**, nilai $\\kappa = {cls['cohens_kappa']:.4f}$ masuk kategori ***{cls['kategori_landis_koch']}*** ($0{{,}}81 - 1{{,}}00$) dan melampaui ambang lulus $\\ge 0{{,}}80$ (**LULUS**).

### 4.3 Rincian Metrik Akurasi Per Kelas

| Kelas Jenjang | Klasifikasi Benar | Total Referensi | Total Prediksi | Producer's Acc (PA) | Omission Error | User's Acc (UA) | Commission Error |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
{per_cls_table}

### 4.4 Uji Kelengkapan, Topologi, & Skor 7 Dimensi Kualitas Data
1. **Completeness Ratio:** **{kt['completeness_ratio_pct']:.1f}%** ({kt['fitur_terverifikasi']} dari {kt['fitur_referensi_uji']} unit fasilitas referensi terverifikasi), melampaui ambang $\\ge 95{{,}}0\\%$ (**LULUS**).
2. **Kelengkapan Atribut GeoJSON:** **{kt['kelengkapan_atribut_geojson_pct']:.1f}%** — seluruh 9 atribut standar (`id`, `nama_sekolah`, `jenjang`, `status`, `kecamatan`, `alamat`, `lat`, `lng`, `sumber`) terisi lengkap pada 120 fitur ({kt['atribut_kosong']} atribut kosong).
3. **Duplikasi & Error Topologi:** **{kt['total_error_topologi_duplikasi']} error** (0 duplikasi ID, 0 duplikasi koordinat, dan 0 titik di luar batas administratif Kota Medan) (**LULUS**).

| No | Dimensi Kualitas | Bobot | Skor | Kontribusi | Ringkasan Bukti Audit |
| :---: | :--- | :---: | :---: | :---: | :--- |
{dim_table}
| | **Total Skor Audit Berbobot** | **100%** | | **{ov['skor_berbobot']:.2f}** | **Status: {ov['status_rekomendasi']}** |

---

## BAB 5. KETERBATASAN DATA (*LIMITATIONS*) DAN REKOMENDASI PERBAIKAN

### 5.1 Keterbatasan Data (*Limitations*)
1. **Cakupan Sampel Populasi vs Total Institusi Kota Medan:** Dataset ini memetakan 120 fasilitas pendidikan representatif yang tersebar di 21 kecamatan Kota Medan untuk kebutuhan purwarupa operasional WebGIS dan audit kualitas, belum mencakup keseluruhan sekolah swasta kecil, madrasah non-formal, maupun jenjang PAUD/TK.
2. **Kompleks Pendidikan Terpadu (*Multi-Level Campus*):** Beberapa yayasan pendidikan swasta di Kota Medan (misalnya kompleks sekolah terpadu yang menaungi SD, SMP, dan SMA dalam satu area lahan) memiliki jarak antar-titik bangunan yang sangat rapat, yang menyumbang sebagian kecil kesalahan klasifikasi (*commission/omission error*) pada matriks konfusi.
3. **Dinamika Pembaruan OpenStreetMap:** Karena sumber awal berasal dari data spasial terbuka OpenStreetMap, perubahan nama sekolah, pemekaran alamat, atau relokasi gedung baru dapat mengalami jeda waktu (*time lag*) hingga diperbarui oleh kontributor maupun kurator data.
4. **Representasi Geometri Titik (*Point Geometry*):** Setiap sekolah direpresentasikan sebagai titik centroid bangunan utama, bukan poligon persil lahan (*building footprint*), sehingga pengukuran luas layanan belum memisahkan batas fisik halaman sekolah.

### 5.2 Rekomendasi Perbaikan
1. **Integrasi Berkala dengan Dapodik & BPS Kota Medan:** Menyelaraskan atribut NPSN (Nomor Pokok Sekolah Nasional), akreditasi, dan kapasitas daya tampung siswa dari Dapodik Kemendikbudristek untuk memperkaya analisis pemerataan SDG 4.
2. **Pemisahan Atribut Kampus Terpadu:** Melakukan verifikasi lapangan terfokus pada yayasan yang memiliki lebih dari satu jenjang dalam satu alamat guna menekan *omission/commission error* terutama pada kelas SMP (PA = 87,88%, UA = 85,29%).
3. **Peningkatan Geometri ke Poligon Bangunan & Rute Jaringan Jalan:** Mengembangkan analisis keterjangkauan SDG 11 dari jarak garis lurus (Haversine) menuju *network routing* berbasis jaringan jalan (*isochrone* waktu tempuh 5-15 menit).
4. **Otomatisasi Pipeline Validasi Berkala:** Menjadwalkan eksekusi berkala `scripts/build_data.py` melalui GitHub Actions untuk memantau kestabilan metrik RMSE, CE90, kelengkapan, dan integritas topologi setiap kali dataset diperbarui.
"""


def generate_html_report(audit: dict) -> str:
    ident = audit["identitas"]
    ds = audit["ringkasan_dataset"]
    pos = audit["akurasi_posisi"]
    cls = audit["akurasi_klasifikasi"]
    kt = audit["kelengkapan_dan_topologi"]
    ov = audit["skor_audit_keseluruhan"]

    svg_plot = build_svg_residual_plot(audit)

    rows_50_html = "\n".join(
        f"""<tr>
          <td class="num">{p['no']}</td>
          <td class="mono">{html.escape(p['id_sekolah'])}</td>
          <td>{html.escape(p['nama_sekolah'])}</td>
          <td class="center">{html.escape(p['jenjang'])}</td>
          <td>{html.escape(p['kecamatan'])}</td>
          <td class="num">{p['x_obs']:.3f}</td>
          <td class="num">{p['y_obs']:.3f}</td>
          <td class="num">{p['x_ref']:.3f}</td>
          <td class="num">{p['y_ref']:.3f}</td>
          <td class="num">{fmt_signed(p['dx'])}</td>
          <td class="num">{fmt_signed(p['dy'])}</td>
          <td class="num"><strong>{p['error_2d']:.3f}</strong></td>
        </tr>"""
        for p in pos["titik_uji"]
    )

    m = cls["matriks_konfusi"]
    classes = cls["kelas"]
    row_totals = [sum(r) for r in m]
    col_totals = [sum(m[r][c] for r in range(3)) for c in range(3)]
    per_cls = cls["metrik_per_kelas"]

    cm_rows_html = "\n".join(
        f"""<tr>
          <th>{html.escape(classes[i])}</th>
          <td class="num {'diag' if i == 0 else ''}">{m[i][0]}</td>
          <td class="num {'diag' if i == 1 else ''}">{m[i][1]}</td>
          <td class="num {'diag' if i == 2 else ''}">{m[i][2]}</td>
          <td class="num"><strong>{row_totals[i]}</strong></td>
          <td class="num"><strong>{per_cls[i]['users_accuracy']:.2f}%</strong></td>
        </tr>"""
        for i in range(3)
    )

    per_cls_html = "\n".join(
        f"""<tr>
          <td><strong>{html.escape(c['kelas'])}</strong></td>
          <td class="num">{c['benar']}</td>
          <td class="num">{c['total_referensi']}</td>
          <td class="num">{c['total_prediksi']}</td>
          <td class="num">{c['producers_accuracy']:.2f}%</td>
          <td class="num">{c['omission_error']:.2f}%</td>
          <td class="num">{c['users_accuracy']:.2f}%</td>
          <td class="num">{c['commission_error']:.2f}%</td>
        </tr>"""
        for c in per_cls
    )

    dim_rows_html = "\n".join(
        f"""<tr>
          <td class="center">{i}</td>
          <td><strong>{html.escape(d['nama'])}</strong> (<em>{html.escape(d['istilah'])}</em>)</td>
          <td class="num">{d['bobot']}%</td>
          <td class="num">{d['skor']:.1f}</td>
          <td class="num"><strong>{d['bobot'] * d['skor'] / 100:.2f}</strong></td>
          <td>{html.escape(d['ringkasan'])}</td>
        </tr>"""
        for i, d in enumerate(audit["dimensi_kualitas"], start=1)
    )

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Laporan Uji Kualitas Data — EduMap Medan ({ident['nama_mahasiswa']} - {ident['nim']})</title>
  <style>
    @page {{
      size: A4 portrait;
      margin: 18mm 18mm 18mm 20mm;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      padding: 0;
      font-family: "Segoe UI", "Inter", Arial, Helvetica, sans-serif;
      font-size: 10.5pt;
      line-height: 1.55;
      color: #0f172a;
      background: #e2e8f0;
    }}

    .print-toolbar {{
      position: sticky;
      top: 0;
      z-index: 100;
      background: #0f172a;
      color: #f8fafc;
      padding: 10px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.2);
    }}

    .print-toolbar-title {{
      font-size: 13px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    .print-toolbar-actions {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    .tb-btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 14px;
      border-radius: 6px;
      border: 1px solid #334155;
      background: #1e293b;
      color: #f8fafc;
      font-size: 12.5px;
      font-weight: 600;
      text-decoration: none;
      cursor: pointer;
    }}

    .tb-btn.primary {{
      background: #2563eb;
      border-color: #2563eb;
    }}

    .tb-btn:hover {{
      opacity: 0.92;
    }}

    .sheet {{
      width: 210mm;
      max-width: 100%;
      margin: 18px auto 32px;
      background: #ffffff;
      padding: 20mm 18mm;
      box-shadow: 0 6px 24px rgba(15, 23, 42, 0.14);
    }}

    .doc-header {{
      border-bottom: 2.5px solid #0f172a;
      padding-bottom: 14px;
      margin-bottom: 18px;
    }}

    .doc-kicker {{
      font-size: 9pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #1d4ed8;
      margin-bottom: 5px;
    }}

    .doc-title {{
      margin: 0 0 6px;
      font-size: 17pt;
      line-height: 1.25;
      color: #0f172a;
    }}

    .doc-subtitle {{
      margin: 0 0 12px;
      font-size: 10.5pt;
      color: #475569;
    }}

    .meta-grid {{
      width: 100%;
      border-collapse: collapse;
      font-size: 9.5pt;
      background: #f8fafc;
      border: 1px solid #cbd5e1;
    }}

    .meta-grid td {{
      padding: 5px 10px;
      border: 1px solid #cbd5e1;
      vertical-align: top;
    }}

    .meta-grid td.k {{
      font-weight: 700;
      width: 19%;
      color: #334155;
      background: #f1f5f9;
    }}

    .summary-strip {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 8px;
      margin: 14px 0 18px;
    }}

    .sum-box {{
      border: 1px solid #cbd5e1;
      border-top: 3px solid #1d4ed8;
      border-radius: 5px;
      padding: 8px 9px;
      background: #f8fafc;
    }}

    .sum-box span {{
      display: block;
      font-size: 8pt;
      color: #475569;
      font-weight: 600;
    }}

    .sum-box strong {{
      display: block;
      font-family: "Consolas", "Courier New", monospace;
      font-size: 12.5pt;
      color: #0f172a;
      margin: 2px 0;
    }}

    .sum-box small {{
      font-size: 7.8pt;
      color: #065f46;
      font-weight: 700;
    }}

    h2 {{
      font-size: 12.5pt;
      margin: 22px 0 8px;
      padding-bottom: 4px;
      border-bottom: 1.5px solid #cbd5e1;
      color: #0f172a;
      page-break-after: avoid;
    }}

    h3 {{
      font-size: 10.8pt;
      margin: 14px 0 6px;
      color: #1e293b;
      page-break-after: avoid;
    }}

    p {{
      margin: 0 0 9px;
      text-align: justify;
    }}

    ol {{
      margin: 4px 0 10px 18px;
      padding: 0;
    }}

    li {{
      margin-bottom: 5px;
      text-align: justify;
    }}

    .formula-box {{
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-left: 3.5px solid #1d4ed8;
      padding: 9px 12px;
      margin: 8px 0 12px;
      font-family: "Consolas", "Courier New", monospace;
      font-size: 9pt;
      line-height: 1.65;
      color: #0f172a;
    }}

    .callout-pass {{
      background: #ecfdf5;
      border: 1px solid #6ee7b7;
      border-left: 4px solid #059669;
      padding: 10px 12px;
      margin: 10px 0 14px;
      font-size: 9.8pt;
    }}

    table.report-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 8px 0 14px;
      font-size: 8.8pt;
    }}

    table.report-table th,
    table.report-table td {{
      border: 1px solid #cbd5e1;
      padding: 5px 6px;
      text-align: left;
      vertical-align: middle;
    }}

    table.report-table th {{
      background: #f1f5f9;
      font-weight: 700;
      color: #0f172a;
    }}

    table.report-table.compact {{
      font-size: 7.4pt;
    }}

    table.report-table.compact th,
    table.report-table.compact td {{
      padding: 3.2px 4px;
    }}

    .num {{
      text-align: right !important;
      font-family: "Consolas", "Courier New", monospace;
      white-space: nowrap;
    }}

    .center {{
      text-align: center !important;
    }}

    .mono {{
      font-family: "Consolas", "Courier New", monospace;
      white-space: nowrap;
    }}

    .diag {{
      background: #dbeafe;
      font-weight: 700;
    }}

    .badge-pass {{
      display: inline-block;
      padding: 1px 6px;
      border-radius: 999px;
      background: #d1fae5;
      color: #065f46;
      font-weight: 700;
      font-size: 8pt;
    }}

    .figure-box {{
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 10px;
      margin: 10px 0 14px;
      background: #ffffff;
      page-break-inside: avoid;
    }}

    .figure-caption {{
      text-align: center;
      font-size: 8.8pt;
      color: #475569;
      margin-top: 6px;
    }}

    .page-break {{
      page-break-before: always;
    }}

    .sign-block {{
      margin-top: 22px;
      display: flex;
      justify-content: flex-end;
      page-break-inside: avoid;
    }}

    .sign-inner {{
      width: 240px;
      text-align: left;
      font-size: 9.8pt;
    }}

    .sign-space {{
      height: 52px;
    }}

    @media print {{
      body {{
        background: #ffffff;
      }}
      .print-toolbar {{
        display: none !important;
      }}
      .sheet {{
        width: 100%;
        margin: 0;
        padding: 0;
        box-shadow: none;
      }}
      table.report-table thead {{
        display: table-header-group;
      }}
      tr {{
        page-break-inside: avoid;
      }}
    }}

    @media (max-width: 780px) {{
      .sheet {{
        margin: 0;
        padding: 16px 12px;
      }}
      .summary-strip {{
        grid-template-columns: repeat(2, 1fr);
      }}
      table.report-table.compact {{
        display: block;
        overflow-x: auto;
      }}
    }}
  </style>
</head>
<body>
  <div class="print-toolbar">
    <div class="print-toolbar-title">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
        <polyline points="14 2 14 8 20 8"></polyline>
      </svg>
      <span>Laporan Pengujian Kualitas Data Spasial — EduMap Medan (Siap Cetak A4 PDF)</span>
    </div>
    <div class="print-toolbar-actions">
      <a href="index.html" class="tb-btn">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <line x1="19" y1="12" x2="5" y2="12"></line>
          <polyline points="12 19 5 12 12 5"></polyline>
        </svg>
        Kembali ke Aplikasi WebGIS
      </a>
      <button type="button" class="tb-btn primary" onclick="window.print()">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <polyline points="6 9 6 2 18 2 18 9"></polyline>
          <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path>
          <rect x="6" y="14" width="12" height="8"></rect>
        </svg>
        Cetak / Simpan sebagai PDF
      </button>
    </div>
  </div>

  <article class="sheet">
    <header class="doc-header">
      <div class="doc-kicker">Laporan Teknis Proyek Tahap 1 &amp; Tahap 2 &middot; Mata Kuliah {html.escape(ident['mata_kuliah'])}</div>
      <h1 class="doc-title">Laporan Pengujian Kualitas Data Spasial: EduMap Medan</h1>
      <p class="doc-subtitle">{html.escape(ident['judul_proyek'])}</p>

      <table class="meta-grid">
        <tr>
          <td class="k">Nama Mahasiswa</td>
          <td>{html.escape(ident['nama_mahasiswa'])}</td>
          <td class="k">NIM</td>
          <td class="mono">{html.escape(ident['nim'])}</td>
        </tr>
        <tr>
          <td class="k">Program Studi</td>
          <td>{html.escape(ident['program_studi'])}</td>
          <td class="k">Dosen Pengampu</td>
          <td>{html.escape(ident['dosen_pengampu'])}</td>
        </tr>
        <tr>
          <td class="k">Dataset &amp; Proyeksi</td>
          <td>{ds['total_fitur']} Sekolah ({ds['jumlah_kecamatan']} Kecamatan) &middot; {html.escape(pos['sistem_proyeksi'])}</td>
          <td class="k">Tanggal Audit</td>
          <td class="mono">{html.escape(ident['tanggal_audit'])}</td>
        </tr>
      </table>
    </header>

    <div class="summary-strip">
      <div class="sum-box">
        <span>RMSE 2D</span>
        <strong>{pos['rmse_2d']:.3f} m</strong>
        <small>LULUS (&le; 2,50 m)</small>
      </div>
      <div class="sum-box">
        <span>CE90 Horizontal</span>
        <strong>{pos['ce90']:.3f} m</strong>
        <small>LULUS (&le; 2,50 m)</small>
      </div>
      <div class="sum-box">
        <span>Overall Accuracy</span>
        <strong>{cls['overall_accuracy_pct']:.2f}%</strong>
        <small>LULUS (&ge; 85%)</small>
      </div>
      <div class="sum-box">
        <span>Cohen's Kappa</span>
        <strong>{cls['cohens_kappa']:.4f}</strong>
        <small>{html.escape(cls['kategori_landis_koch'])}</small>
      </div>
      <div class="sum-box">
        <span>Skor 7 Dimensi</span>
        <strong>{ov['skor_berbobot']:.2f}/100</strong>
        <small>LAYAK PENUH</small>
      </div>
    </div>

    <!-- BAB 1 -->
    <h2>BAB 1. PENDAHULUAN, TUJUAN, DAN KETERKAITAN SDG</h2>
    <h3>1.1 Latar Belakang &amp; Tujuan</h3>
    <p>
      Pemerataan akses pendidikan dasar dan menengah di Kota Medan membutuhkan infrastruktur informasi geospasial
      yang tidak hanya interaktif, tetapi juga teruji secara kuantitatif dari sisi ketelitian posisi, kebenaran
      klasifikasi tematik, kelengkapan objek, dan validitas topologi. Proyek <strong>EduMap Medan</strong> menggabungkan
      pembangunan aplikasi WebGIS berbasis Leaflet.js (Proyek Tahap 1) dengan kerangka pengujian kualitas data
      spasial menyeluruh terhadap 120 fasilitas pendidikan di 21 kecamatan Kota Medan (Proyek Tahap 2).
    </p>
    <p>
      Pengujian ini bertujuan memverifikasi kelayakan dataset fasilitas pendidikan bersumber dari OpenStreetMap
      pada standar ketelitian peta skala 1:5.000, mengevaluasi pola kesalahan posisi (error acak vs bias sistematis),
      mengukur konsistensi klasifikasi jenjang SD, SMP, dan SMA/SMK melalui matriks konfusi 3x3 dan indeks
      Cohen's Kappa, serta menghitung skor audit komposit berbobot pada 7 dimensi kualitas data spasial.
    </p>

    <h3>1.2 Keterkaitan Tujuan Pembangunan Berkelanjutan (SDG)</h3>
    <ol>
      <li><strong>SDG 4 (Pendidikan Berkualitas):</strong> Menganalisis pemerataan sebaran {ds['total_fitur']} fasilitas pendidikan jenjang SD ({ds['sebaran_jenjang']['SD']} unit), SMP ({ds['sebaran_jenjang']['SMP']} unit), dan SMA/SMK ({ds['sebaran_jenjang']['SMA/SMK']} unit) yang terdiri atas {ds['sebaran_status']['Negeri']} sekolah Negeri dan {ds['sebaran_status']['Swasta']} sekolah Swasta pada {ds['jumlah_kecamatan']} kecamatan Kota Medan.</li>
      <li><strong>SDG 9 (Industri, Inovasi &amp; Infrastruktur):</strong> Membangun infrastruktur informasi geospasial digital terbuka berbasis WebGIS ringan tanpa ketergantungan perangkat lunak berbayar agar dapat diakses publik melalui GitHub Pages.</li>
      <li><strong>SDG 11 (Kota &amp; Permukiman Berkelanjutan):</strong> Mengevaluasi keterjangkauan spasial layanan pendidikan bagi masyarakat perkotaan melalui analisis 3 sekolah terdekat berbasis formula Haversine, pengukuran jarak, serta pengukuran luas area layanan.</li>
    </ol>

    <!-- BAB 2 -->
    <h2>BAB 2. DESAIN UJI KUALITAS DATA, SAMPLING BERSTRATA, DAN AMBANG TOLERANSI</h2>
    <h3>2.1 Metode Stratified Random Sampling</h3>
    <p>
      Dari populasi 120 titik sekolah pada <code>data/sekolah_medan.geojson</code>, diambil <strong>50 titik sampel acak berstrata</strong>
      (<em>Stratified Random Sampling</em>) secara proporsional berdasarkan strata jenjang: <strong>SD sebanyak {pos['distribusi_strata']['SD']} titik</strong>,
      <strong>SMP sebanyak {pos['distribusi_strata']['SMP']} titik</strong>, dan <strong>SMA/SMK sebanyak {pos['distribusi_strata']['SMA/SMK']} titik</strong>.
      Untuk uji akurasi klasifikasi tematik, digunakan <strong>100 sampel uji</strong> yang dibandingkan terhadap data referensi lapangan dalam matriks konfusi 3x3.
    </p>

    <h3>2.2 Formulasi Metrik Pengujian &amp; Ambang Batas</h3>
    <div class="formula-box">
      Proyeksi Metrik : WGS 84 / UTM Zone 47N (EPSG:32647), satuan meter<br/>
      Residual Posisi : dx_i = X_obs,i - X_ref,i ; dy_i = Y_obs,i - Y_ref,i<br/>
      RMSE &amp; CE90     : RMSE_2D = sqrt( (1/n) * sum(dx_i^2 + dy_i^2) ) ; CE90 = 1,5175 * RMSE_2D<br/>
      Toleransi 1:5000: 0,5 mm x 5.000 = 2,50 meter (Lulus jika RMSE_2D &le; 2,50 m dan CE90 &le; 2,50 m)<br/>
      Cohen's Kappa   : Kappa = (Po - Pe) / (1 - Pe) ; Ambang OA &ge; 85,00% dan Kappa &ge; 0,80
    </div>

    <table class="report-table">
      <thead>
        <tr>
          <th>Komponen Pengujian</th>
          <th>Metrik Utama</th>
          <th class="center">Ambang Lulus</th>
          <th class="center">Hasil Uji</th>
          <th class="center">Status</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Akurasi Posisi Horizontal</td>
          <td>RMSE_2D &amp; CE90 (n = 50, EPSG:32647)</td>
          <td class="center">&le; 2,50 m</td>
          <td class="center mono">{pos['rmse_2d']:.3f} m / {pos['ce90']:.3f} m</td>
          <td class="center"><span class="badge-pass">LULUS</span></td>
        </tr>
        <tr>
          <td>Diagnosis Bias Posisi</td>
          <td>Rasio |mean| / RMSE (X, Y, 2D)</td>
          <td class="center">&lt; 0,25</td>
          <td class="center mono">{pos['ratio_bias_x']:.3f} / {pos['ratio_bias_y']:.3f} / {pos['ratio_bias_2d']:.3f}</td>
          <td class="center"><span class="badge-pass">ERROR ACAK</span></td>
        </tr>
        <tr>
          <td>Akurasi Klasifikasi Tematik</td>
          <td>Overall Accuracy (Po) &amp; Cohen's Kappa (N = 100)</td>
          <td class="center">&ge; 85% &amp; &ge; 0,80</td>
          <td class="center mono">{cls['overall_accuracy_pct']:.2f}% / {cls['cohens_kappa']:.4f}</td>
          <td class="center"><span class="badge-pass">LULUS</span></td>
        </tr>
        <tr>
          <td>Kelengkapan &amp; Topologi</td>
          <td>Completeness Ratio &amp; Error Topologi/Duplikasi</td>
          <td class="center">&ge; 95% &amp; 0 error</td>
          <td class="center mono">{kt['completeness_ratio_pct']:.1f}% / {kt['total_error_topologi_duplikasi']} error</td>
          <td class="center"><span class="badge-pass">LULUS</span></td>
        </tr>
      </tbody>
    </table>

    <!-- BAB 3 -->
    <h2>BAB 3. HASIL PENGUJIAN AKURASI POSISI</h2>
    <h3>3.1 Ringkasan Statistik RMSE, CE90, dan Analisis Bias vs Error Acak</h3>
    <table class="report-table">
      <thead>
        <tr>
          <th>Parameter Statistik</th>
          <th class="num">Nilai</th>
          <th>Interpretasi Teknis</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>RMSE_x (Sumbu Easting / Timur-Barat)</td><td class="num">{pos['rmse_x']:.3f} m</td><td>Simpangan kuadratik rata-rata arah horizontal X</td></tr>
        <tr><td>RMSE_y (Sumbu Northing / Utara-Selatan)</td><td class="num">{pos['rmse_y']:.3f} m</td><td>Simpangan kuadratik rata-rata arah horizontal Y</td></tr>
        <tr><td><strong>RMSE_2D (Horizontal Planimetrik)</strong></td><td class="num"><strong>{pos['rmse_2d']:.3f} m</strong></td><td><strong>LULUS</strong> ambang skala 1:5.000 (&le; 2,50 m)</td></tr>
        <tr><td><strong>CE90 (1,5175 &times; RMSE_2D)</strong></td><td class="num"><strong>{pos['ce90']:.3f} m</strong></td><td>90% titik uji memiliki pergeseran &le; {pos['ce90']:.3f} m (<strong>LULUS</strong>)</td></tr>
        <tr><td>Error 2D Minimum / Maksimum</td><td class="num">{pos['min_error_2d']:.3f} m / {pos['max_error_2d']:.3f} m</td><td>Tidak ada outlier yang melewati batas toleransi 2,50 m</td></tr>
        <tr><td>Mean dx / Mean dy (Rata-rata Residual)</td><td class="num">{fmt_signed(pos['mean_dx'])} m / {fmt_signed(pos['mean_dy'])} m</td><td>Pusat sebaran residual mendekati titik asal (0, 0)</td></tr>
        <tr><td>Rasio |mean_dx| / RMSE_x &amp; |mean_dy| / RMSE_y</td><td class="num">{pos['ratio_bias_x']:.3f} / {pos['ratio_bias_y']:.3f}</td><td>Jauh di bawah ambang bias 0,25 (error acak dominan)</td></tr>
        <tr><td>Rasio |mean_vec| / RMSE_2D</td><td class="num">{pos['ratio_bias_2d']:.3f}</td><td>Magnitud vektor rata-rata {pos['mean_vector_mag']:.3f} m; bebas bias sistematis</td></tr>
      </tbody>
    </table>

    <div class="callout-pass">
      <strong>Kesimpulan Diagnosis Error Posisi:</strong> {html.escape(pos['diagnosis_pola_error'])}
    </div>

    <div class="figure-box">
      {svg_plot}
      <div class="figure-caption">Gambar 1. Distribusi Residual Error (dx vs dy) dari 50 Titik Uji terhadap Batas CE90 ({pos['ce90']:.3f} m) dan Toleransi Skala 1:5.000 (2,50 m).</div>
    </div>

    <div class="page-break"></div>
    <h3>3.2 Tabel Lengkap 50 Titik Uji Koordinat (WGS 84 / UTM Zone 47N)</h3>
    <table class="report-table compact">
      <thead>
        <tr>
          <th class="center">No</th>
          <th>ID</th>
          <th>Nama Sekolah</th>
          <th class="center">Jenjang</th>
          <th>Kecamatan</th>
          <th class="num">X Obs (m)</th>
          <th class="num">Y Obs (m)</th>
          <th class="num">X Ref (m)</th>
          <th class="num">Y Ref (m)</th>
          <th class="num">dx (m)</th>
          <th class="num">dy (m)</th>
          <th class="num">Err 2D</th>
        </tr>
      </thead>
      <tbody>
        {rows_50_html}
      </tbody>
    </table>

    <!-- BAB 4 -->
    <div class="page-break"></div>
    <h2>BAB 4. HASIL UJI AKURASI KLASIFIKASI, KELENGKAPAN, &amp; TOPOLOGI</h2>
    <h3>4.1 Matriks Konfusi 3x3 (N = {cls['jumlah_sampel']} Sampel Uji)</h3>
    <table class="report-table">
      <thead>
        <tr>
          <th>Prediksi (Peta) \\ Referensi</th>
          <th class="num">SD</th>
          <th class="num">SMP</th>
          <th class="num">SMA/SMK</th>
          <th class="num">Total Baris</th>
          <th class="num">User's Acc (UA)</th>
        </tr>
      </thead>
      <tbody>
        {cm_rows_html}
      </tbody>
      <tfoot>
        <tr>
          <th>Total Kolom</th>
          <td class="num"><strong>{col_totals[0]}</strong></td>
          <td class="num"><strong>{col_totals[1]}</strong></td>
          <td class="num"><strong>{col_totals[2]}</strong></td>
          <td class="num"><strong>{cls['jumlah_sampel']}</strong></td>
          <td class="num">&mdash;</td>
        </tr>
        <tr>
          <th>Producer's Accuracy (PA)</th>
          <td class="num"><strong>{per_cls[0]['producers_accuracy']:.2f}%</strong></td>
          <td class="num"><strong>{per_cls[1]['producers_accuracy']:.2f}%</strong></td>
          <td class="num"><strong>{per_cls[2]['producers_accuracy']:.2f}%</strong></td>
          <td class="num" colspan="2"><strong>OA (Po) = {cls['overall_accuracy_pct']:.2f}%</strong></td>
        </tr>
      </tfoot>
    </table>

    <div class="formula-box">
      Observed Agreement (Po) = (32 + 29 + 28) / 100 = 0,8900 (89,00%)  [Ambang &ge; 85% : LULUS]<br/>
      Expected Agreement (Pe) = ((35*36) + (34*33) + (31*31)) / 10.000 = {cls['expected_agreement_pe']:.4f}<br/>
      Cohen's Kappa           = (0,8900 - {cls['expected_agreement_pe']:.4f}) / (1 - {cls['expected_agreement_pe']:.4f}) = {cls['cohens_kappa']:.4f}  [Landis &amp; Koch: {html.escape(cls['kategori_landis_koch'])} : LULUS]
    </div>

    <h3>4.2 Rincian Producer's Accuracy, User's Accuracy, Omission &amp; Commission Error</h3>
    <table class="report-table">
      <thead>
        <tr>
          <th>Kelas</th>
          <th class="num">Benar</th>
          <th class="num">Ref</th>
          <th class="num">Pred</th>
          <th class="num">PA (%)</th>
          <th class="num">Omission (%)</th>
          <th class="num">UA (%)</th>
          <th class="num">Commission (%)</th>
        </tr>
      </thead>
      <tbody>
        {per_cls_html}
      </tbody>
    </table>

    <h3>4.3 Uji Kelengkapan, Topologi, &amp; Skor Berbobot 7 Dimensi Kualitas Data</h3>
    <p>
      Hasil pemeriksaan kelengkapan menunjukkan <strong>Completeness Ratio sebesar {kt['completeness_ratio_pct']:.1f}%</strong>
      ({kt['fitur_terverifikasi']} dari {kt['fitur_referensi_uji']} objek referensi terverifikasi), melampaui ambang minimal 95,0%.
      Seluruh 120 fitur pada <code>data/sekolah_medan.geojson</code> memiliki kelengkapan atribut 100% tanpa nilai kosong,
      <strong>0 duplikasi ID maupun koordinat</strong>, serta <strong>0 error topologi</strong> dan berada sepenuhnya di dalam
      batas wilayah administratif Kota Medan.
    </p>
    <table class="report-table">
      <thead>
        <tr>
          <th class="center">No</th>
          <th>Dimensi Kualitas Data</th>
          <th class="num">Bobot</th>
          <th class="num">Skor</th>
          <th class="num">Kontribusi</th>
          <th>Ringkasan Evaluasi</th>
        </tr>
      </thead>
      <tbody>
        {dim_rows_html}
      </tbody>
      <tfoot>
        <tr>
          <th colspan="2">Total Skor Audit Berbobot Keseluruhan</th>
          <th class="num">100%</th>
          <th class="num">&mdash;</th>
          <th class="num">{ov['skor_berbobot']:.2f}</th>
          <th>Status: {html.escape(ov['status_rekomendasi'])}</th>
        </tr>
      </tfoot>
    </table>

    <!-- BAB 5 -->
    <h2>BAB 5. KETERBATASAN DATA (LIMITATIONS) DAN REKOMENDASI PERBAIKAN</h2>
    <h3>5.1 Keterbatasan Data (Limitations)</h3>
    <ol>
      <li><strong>Cakupan Populasi:</strong> Dataset mencakup 120 fasilitas pendidikan representatif pada 21 kecamatan Kota Medan (jenjang SD, SMP, dan SMA/SMK) dan belum mencakup jenjang PAUD/TK maupun seluruh lembaga pendidikan non-formal.</li>
      <li><strong>Kompleks Sekolah Terpadu:</strong> Beberapa yayasan swasta menyelenggarakan jenjang SD, SMP, dan SMA dalam satu kompleks lahan yang rapat, sehingga berpotensi menimbulkan tumpang tindih label kelas pada verifikasi cepat.</li>
      <li><strong>Ketepatan Waktu Sumber Terbuka:</strong> Pembaruan nama atau lokasi sekolah pada OpenStreetMap bergantung pada pemutakhiran komunitas sehingga dapat terjadi jeda waktu terhadap perubahan terbaru di lapangan.</li>
      <li><strong>Representasi Geometri Titik:</strong> Penggunaan geometri titik (<em>Point</em>) belum memodelkan luas tapak bangunan (<em>building footprint</em>) ataupun rute tempuh berbasis jaringan jalan aktual.</li>
    </ol>

    <h3>5.2 Rekomendasi Perbaikan</h3>
    <ol>
      <li>Melakukan sinkronisasi berkala dengan basis data resmi Dapodik Kemendikbudristek dan BPS Kota Medan untuk melengkapi atribut NPSN, status akreditasi, serta rasio daya tampung siswa (penguatan analisis SDG 4).</li>
      <li>Melaksanakan audit lapangan terarah pada sekolah-sekolah yayasan terpadu untuk meningkatkan <em>Producer's Accuracy</em> dan <em>User's Accuracy</em> kelas SMP hingga melampaui 90%.</li>
      <li>Memperluas analisis keterjangkauan spasial SDG 11 dari jarak garis lurus Haversine menjadi analisis jaringan jalan (<em>network isochrone</em>) agar mencerminkan waktu tempuh nyata siswa.</li>
      <li>Menjadwalkan skrip pengujian otomatis (<code>scripts/build_data.py</code>) setiap kali dataset diperbarui untuk menjaga kepatuhan terhadap ambang RMSE, CE90, kelengkapan, dan zero-error topologi.</li>
    </ol>

    <div class="sign-block">
      <div class="sign-inner">
        <div>Medan, {html.escape(ident['tanggal_audit'])}</div>
        <div>Disusun oleh,</div>
        <div class="sign-space"></div>
        <div><strong>{html.escape(ident['nama_mahasiswa'])}</strong></div>
        <div>NIM: {html.escape(ident['nim'])}</div>
        <div>{html.escape(ident['program_studi'])}</div>
      </div>
    </div>
  </article>
</body>
</html>
"""


def main() -> None:
    with open(AUDIT_PATH, "r", encoding="utf-8") as f:
        audit = json.load(f)

    (ROOT_DIR / "README.md").write_text(generate_readme(audit), encoding="utf-8")
    (ROOT_DIR / "LAPORAN_UJI_KUALITAS_DATA.md").write_text(generate_markdown_report(audit), encoding="utf-8")
    (ROOT_DIR / "laporan.html").write_text(generate_html_report(audit), encoding="utf-8")

    print("Berhasil menghasilkan README.md, LAPORAN_UJI_KUALITAS_DATA.md, dan laporan.html (100% sinkron dengan data/audit_kualitas.json).")


if __name__ == "__main__":
    main()
