# EduMap Medan — Sistem Informasi Geografis & Audit Kualitas Data Fasilitas Pendidikan Kota Medan

Aplikasi WebGIS interaktif dan dashboard audit kualitas data spasial untuk pemetaan serta evaluasi mutu data fasilitas pendidikan jenjang SD, SMP, dan SMA/SMK di 21 kecamatan Kota Medan. Proyek ini dibangun untuk memenuhi rubrik **Proyek Tahap 1** dan **Proyek Tahap 2** mata kuliah **Pengembangan SIG Web**.

## Identitas Proyek

| Informasi | Keterangan |
| :--- | :--- |
| **Judul Proyek** | EduMap Medan — Sistem Informasi Geografis & Audit Kualitas Data Fasilitas Pendidikan Kota Medan |
| **Nama Mahasiswa** | Reza Pahlepi |
| **NIM** | 241712010 |
| **Program Studi** | D3 Teknik Informatika, Universitas Sumatera Utara |
| **Mata Kuliah** | Pengembangan SIG Web |
| **Dosen Pengampu** | Dr. Syahriol Sitorus, M.IT |
| **Sumber Data Spasial** | OpenStreetMap (120 fitur titik valid pada 21 kecamatan Kota Medan) |
| **Sistem Koordinat** | WGS 84 (`EPSG:4326`) & WGS 84 / UTM Zone 47N (`EPSG:32647`) |

## Keterkaitan Tujuan Pembangunan Berkelanjutan (SDG)

1. **SDG 4 (Pendidikan Berkualitas):** Analisis pemerataan sebaran fasilitas pendidikan jenjang SD (44 unit), SMP (38 unit), dan SMA/SMK (38 unit) di seluruh 21 kecamatan Kota Medan.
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
  - **Alat Ukur Luas:** Menggambar poligon interaktif dan menghitung luas area geodesik menggunakan metode *spherical shoelace* ($	ext{m}^2$, ha, dan $	ext{km}^2$).
- **Desain Modern & Mode Gelap/Terang:** Antarmuka minimalis kontras tinggi dengan tombol **Dark Mode / Light Mode** tersimpan otomatis di `localStorage`.

### Proyek Tahap 2 — Dashboard Audit Kualitas Data Spasial
- **7 Dimensi Kualitas Data & Simulator Skor Berbobot:** Visualisasi dan slider interaktif 7 dimensi (Akurasi, Kelengkapan, Konsistensi, Validitas, Presisi, Ketepatan Waktu, Keunikan) yang memperbarui skor akhir dan status rekomendasi secara *real-time*.
- **Uji Akurasi Posisi (50 Titik Sampel Berstrata, `EPSG:32647`):** Perhitungan `RMSE_x`, `RMSE_y`, `RMSE_2D`, `CE90`, diagnosis bias sistematis vs error acak (`mean_dx`, `mean_dy`, rasio `|mean|/RMSE`), grafik *scatter plot* residual Chart.js, serta tabel interaktif 50 titik uji.
- **Matriks Konfusi 3x3 Interaktif (100 Sampel Uji):** Terisi otomatis dari `data/audit_kualitas.json` dan dapat diedit langsung untuk simulasi ulang `Overall Accuracy (Po)`, `Expected Agreement (Pe)`, `Cohen's Kappa`, `Producer's Accuracy (PA)`, `User's Accuracy (UA)`, serta skala **Landis & Koch**.
- **Visualisasi Sebaran Error di Peta:** Tombol **"Tampilkan Sebaran Error di Peta"** menyorot langsung 50 titik uji beserta garis vektor pergeseran antara titik observasi dan *ground truth*.

## Ringkasan Hasil Audit Kualitas Data

| Parameter Pengujian | Hasil Terukur | Ambang Batas | Status |
| :--- | :---: | :---: | :---: |
| **Total Fitur Dataset** | 120 sekolah (21 kecamatan) | 120 fitur valid | LULUS |
| **RMSE_x (Timur-Barat)** | 0.594 m | - | Terukur |
| **RMSE_y (Utara-Selatan)** | 0.608 m | - | Terukur |
| **RMSE_2D (Horizontal)** | 0.850 m | <= 2.50 m (skala 1:5.000) | LULUS |
| **CE90 (90% Circular Error)** | 1.290 m | <= 2.50 m (skala 1:5.000) | LULUS |
| **Rasio Bias (\|mean\|/RMSE)** | X: 0.075, Y: 0.063, 2D: 0.069 | < 0,25 (Error Acak Dominan) | LULUS |
| **Overall Accuracy (Po)** | 89.00% | >= 85,00% | LULUS |
| **Expected Agreement (Pe)** | 0.3343 | - | Terukur |
| **Cohen's Kappa** | 0.8348 (Almost Perfect) | >= 0,80 | LULUS |
| **Completeness Ratio** | 98.5% (197/200) | >= 95,0% | LULUS |
| **Duplikasi & Error Topologi** | 0 error | 0 error | LULUS |
| **Skor Audit 7 Dimensi** | **94.55 / 100** | >= 90,00 (Layak Penuh) | **LAYAK OPERASIONAL PENUH** |

### Rincian Skor 7 Dimensi Kualitas Data Spasial

| No | Dimensi Kualitas | Bobot | Skor | Kontribusi |
| :---: | :--- | :---: | :---: | :---: |
| 1 | Akurasi (*Accuracy*) | 25% | 92.0 | 23.00 |
| 2 | Kelengkapan (*Completeness*) | 20% | 98.5 | 19.70 |
| 3 | Konsistensi (*Consistency*) | 15% | 96.0 | 14.40 |
| 4 | Validitas (*Validity*) | 15% | 95.0 | 14.25 |
| 5 | Presisi (*Precision*) | 10% | 94.0 | 9.40 |
| 6 | Ketepatan Waktu (*Timeliness*) | 10% | 88.0 | 8.80 |
| 7 | Keunikan (*Uniqueness*) | 5% | 100.0 | 5.00 |
| | **Total Skor Audit Berbobot** | **100%** | | **94.55** |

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
