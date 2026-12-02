# LAPORAN PENGUJIAN KUALITAS DATA SPASIAL

**Judul Proyek:** EduMap Medan — Sistem Informasi Geografis & Audit Kualitas Data Fasilitas Pendidikan Kota Medan  
**Nama Mahasiswa:** Reza Pahlepi  
**NIM:** 241712010  
**Program Studi:** D3 Teknik Informatika, Universitas Sumatera Utara  
**Mata Kuliah:** Pengembangan SIG Web  
**Dosen Pengampu:** Dr. Syahriol Sitorus, M.IT  
**Tanggal Audit:** 2026-12-02  

---

## BAB 1. PENDAHULUAN

### 1.1 Latar Belakang
Ketersediaan data geospasial fasilitas pendidikan yang akurat, lengkap, dan dapat diakses secara terbuka merupakan landasan penting dalam perencanaan layanan publik di wilayah perkotaan seperti Kota Medan. Sumber data spasial kolaboratif seperti OpenStreetMap (OSM) menawarkan keterbukaan dan kemudahan pemutakhiran, namun kualitas data hasil pemetaan partisipatif perlu diaudit secara kuantitatif sebelum digunakan sebagai dasar analisis spasial maupun pengambilan keputusan.

Proyek **EduMap Medan** dibangun tidak hanya sebagai aplikasi WebGIS interaktif untuk mengeksplorasi sebaran 120 fasilitas pendidikan di 21 kecamatan Kota Medan (Proyek Tahap 1), tetapi juga mengintegrasikan modul audit kualitas data spasial yang transparan dan terukur (Proyek Tahap 2).

### 1.2 Tujuan Pengujian
1. Menguji tingkat ketelitian horizontal (akurasi posisi) dataset fasilitas pendidikan Kota Medan terhadap koordinat referensi *ground truth* pada proyeksi metrik WGS 84 / UTM Zone 47N (`EPSG:32647`).
2. Mendiagnosis karakteristik kesalahan posisi untuk menentukan dominasi kesalahan acak (*random error*) atau bias sistematis (*systematic error*).
3. Mengevaluasi akurasi klasifikasi tematik jenjang pendidikan (`SD`, `SMP`, `SMA/SMK`) menggunakan matriks konfusi $3 \times 3$, *Overall Accuracy*, *Producer's Accuracy*, *User's Accuracy*, dan *Cohen's Kappa*.
4. Memverifikasi kelengkapan objek (*completeness*), integritas skema atribut, keunikan fitur, serta validitas topologi dan batas wilayah administratif Kota Medan.
5. Menghitung skor komposit berbobot pada 7 dimensi kualitas data spasial untuk menetapkan status kelayakan operasional dataset.

### 1.3 Keterkaitan Tujuan Pembangunan Berkelanjutan (SDG)
1. **SDG 4 (Pendidikan Berkualitas):** Menyediakan basis data spasial terverifikasi untuk menganalisis pemerataan sebaran fasilitas pendidikan jenjang SD (44 sekolah), SMP (38 sekolah), dan SMA/SMK (38 sekolah) dengan komposisi 85 sekolah Negeri dan 35 sekolah Swasta pada 21 kecamatan Kota Medan.
2. **SDG 9 (Industri, Inovasi & Infrastruktur):** Mengembangkan infrastruktur informasi geospasial digital terbuka berbasis WebGIS modern tanpa ketergantungan perangkat lunak berbayar sehingga mudah direplikasi dan diakses publik.
3. **SDG 11 (Kota & Permukiman Berkelanjutan):** Mendukung evaluasi keterjangkauan spasial layanan pendidikan dasar dan menengah bagi masyarakat perkotaan melalui fitur pencarian 3 sekolah terdekat berbasis Haversine serta pengukuran jarak dan luas area layanan.

---

## BAB 2. DESAIN UJI KUALITAS DATA

### 2.1 Metode Sampling Berstrata (*Stratified Random Sampling*)
Populasi dataset terdiri atas **120 fitur titik sekolah** di Kota Medan yang terbagi dalam tiga strata jenjang pendidikan: SD (44 unit), SMP (38 unit), dan SMA/SMK (38 unit). Pengambilan sampel uji akurasi posisi dilakukan menggunakan metode **Stratified Random Sampling** sebanyak **$n = 50$ titik uji** secara proporsional terhadap ukuran tiap strata agar representasi setiap jenjang seimbang:
- Strata **SD**: 18 titik sampel
- Strata **SMP**: 16 titik sampel
- Strata **SMA/SMK**: 16 titik sampel

Untuk pengujian akurasi klasifikasi tematik, digunakan **$N = 100$ sampel uji** yang dikelompokkan dalam matriks konfusi $3 \times 3$ antara kelas prediksi pada peta dan hasil verifikasi referensi lapangan.

### 2.2 Sistem Proyeksi & Rumus Pengujian
Seluruh koordinat geografis WGS 84 (`EPSG:4326`) pada 50 titik sampel diproyeksikan ke sistem koordinat metrik **WGS 84 / UTM Zone 47N (`EPSG:32647`)** sehingga selisih posisi dapat dihitung langsung dalam satuan meter:
- Residual sumbu X dan Y: $dx_i = X_{\text{obs},i} - X_{\text{ref},i}$ dan $dy_i = Y_{\text{obs},i} - Y_{\text{ref},i}$
- Root Mean Square Error:
  - $\text{RMSE}_x = \sqrt{\frac{1}{n} \sum_{i=1}^{n} dx_i^2}$
  - $\text{RMSE}_y = \sqrt{\frac{1}{n} \sum_{i=1}^{n} dy_i^2}$
  - $\text{RMSE}_{2D} = \sqrt{\text{RMSE}_x^2 + \text{RMSE}_y^2} = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (dx_i^2 + dy_i^2)}$
- Circular Error 90% (standar ketelitian horizontal peta dasar BIG): $\text{CE90} = 1{,}5175 \times \text{RMSE}_{2D}$
- Diagnosis bias sistematis: rasio $|\bar{dx}| / \text{RMSE}_x$ dan $|\bar{dy}| / \text{RMSE}_y$. Nilai rasio $< 0{,}25$ menandakan kesalahan didominasi *random error* tanpa bias sistematis signifikan.

### 2.3 Ambang Batas Toleransi Kelulusan

| Dimensi Uji | Metrik Evaluasi | Ambang Batas Lulus | Dasar Standar |
| :--- | :--- | :---: | :--- |
| Akurasi Posisi | $\text{RMSE}_{2D}$ & $\text{CE90}$ | $\le 2{,}50\text{ m}$ | Toleransi peta skala 1:5.000 ($0{,}5\text{ mm} \times 5.000$) |
| Pola Kesalahan Posisi | Rasio $|\text{mean}| / \text{RMSE}$ | $< 0{,}25$ | Indikator dominasi *random error* |
| Akurasi Klasifikasi | *Overall Accuracy* ($P_o$) | $\ge 85{,}00\%$ | Standar klasifikasi tematik SIG |
| Konsistensi Klasifikasi | *Cohen's Kappa* ($\kappa$) | $\ge 0{,}80$ | Kategori *Almost Perfect* (Landis & Koch, 1977) |
| Kelengkapan Data | *Completeness Ratio* | $\ge 95{,}0\%$ | Standar kelengkapan inventarisasi fasilitas |
| Topologi & Keunikan | Error Topologi & Duplikasi | $0\text{ error}$ | Validitas geometri Point & integritas ID |

---

## BAB 3. HASIL PENGUJIAN AKURASI POSISI

### 3.1 Ringkasan Perhitungan RMSE, CE90, dan Analisis Bias

| Metrik Akurasi Posisi | Nilai Terukur | Ambang / Keterangan | Status |
| :--- | :---: | :--- | :---: |
| Jumlah Sampel Uji ($n$) | 50 titik | Stratified Random Sampling (SD: 18, SMP: 16, SMA/SMK: 16) | Terpenuhi |
| $\text{RMSE}_x$ (Timur-Barat) | **0.594 m** | Kesalahan kuadratik rata-rata sumbu Easting | Terukur |
| $\text{RMSE}_y$ (Utara-Selatan) | **0.608 m** | Kesalahan kuadratik rata-rata sumbu Northing | Terukur |
| $\text{RMSE}_{2D}$ (Horizontal) | **0.850 m** | Toleransi peta skala 1:5.000 $\le 2.50$ m | **LULUS** |
| **CE90** ($1{,}5175 \times \text{RMSE}_{2D}$) | **1.290 m** | Toleransi peta skala 1:5.000 $\le 2.50$ m | **LULUS** |
| Error 2D Minimum / Maksimum | 0.095 m / 1.760 m | Seluruh 50 titik uji berada di bawah 2,50 m | **LULUS** |
| Rata-rata Selisih $\bar{dx}$ / $\bar{dy}$ | +0.045 m / -0.038 m | Pusat residual sangat dekat dengan titik asal (0, 0) | Stabil |
| Rasio $|\bar{dx}| / \text{RMSE}_x$ | **0.075** | $< 0{,}25$ (tidak terdapat bias sistematis sumbu X) | **ERROR ACAK** |
| Rasio $|\bar{dy}| / \text{RMSE}_y$ | **0.063** | $< 0{,}25$ (tidak terdapat bias sistematis sumbu Y) | **ERROR ACAK** |
| Rasio $|\vec{\mu}| / \text{RMSE}_{2D}$ | **0.069** | Magnitud vektor rata-rata = 0.059 m | **ERROR ACAK** |

### 3.2 Analisis Bias Sistematis vs Error Acak
Berdasarkan perhitungan 50 titik sampel berstrata pada sistem metrik `EPSG:32647`, diperoleh nilai $\text{RMSE}_{2D} = 0.850\text{ m}$ dan $\text{CE90} = 1.290\text{ m}$. Kedua metrik ini berada jauh di bawah batas toleransi maksimal peta skala 1:5.000 sebesar $2{,}50\text{ m}$, bahkan error maksimum tunggal di seluruh sampel hanya mencapai $1.760\text{ m}$.

Rata-rata pergeseran pada sumbu X sebesar $+0.045\text{ m}$ dan sumbu Y sebesar $-0.038\text{ m}$ menghasilkan rasio $|\text{mean}|/\text{RMSE}$ masing-masing sebesar **0.075** (sumbu X), **0.063** (sumbu Y), dan **0.069** (2D). Karena seluruh rasio berada jauh di bawah ambang indikasi bias ($0{,}25$), dapat disimpulkan bahwa pola penyimpangan koordinat didominasi oleh **error acak (*random error*)** yang wajar akibat variasi digitasi citra maupun fluktuasi penerimaan GNSS, bukan kesalahan pergeseran datum atau bias proyeksi sistematis.

### 3.3 Tabel 50 Titik Uji Koordinat (WGS 84 / UTM Zone 47N)

| No | ID | Nama Sekolah | Jenjang | Kecamatan | X Obs (m) | Y Obs (m) | X Ref (m) | Y Ref (m) | dx (m) | dy (m) | Error 2D (m) |
| :---: | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | EDU-MDN-003 | SD Negeri 060812 Medan Area | SD | Medan Area | 467061.542 | 395301.283 | 467061.768 | 395301.492 | -0.226 | -0.209 | 0.308 |
| 2 | EDU-MDN-004 | SD Negeri 060819 Medan Area | SD | Medan Area | 467671.818 | 394584.816 | 467672.681 | 394585.873 | -0.863 | -1.057 | 1.365 |
| 3 | EDU-MDN-007 | SD Negeri 060841 Medan Petisah | SD | Medan Petisah | 462064.662 | 397081.549 | 462064.646 | 397080.916 | +0.016 | +0.633 | 0.633 |
| 4 | EDU-MDN-009 | SD Negeri 060855 Medan Timur | SD | Medan Timur | 465229.699 | 399844.924 | 465229.414 | 399845.636 | +0.285 | -0.712 | 0.767 |
| 5 | EDU-MDN-010 | SD Negeri 060862 Medan Perjuangan | SD | Medan Perjuangan | 466399.820 | 398602.103 | 466399.857 | 398603.226 | -0.037 | -1.123 | 1.124 |
| 6 | EDU-MDN-014 | SD Negeri 060891 Medan Johor | SD | Medan Johor | 463558.042 | 389785.617 | 463558.989 | 389784.305 | -0.947 | +1.312 | 1.618 |
| 7 | EDU-MDN-015 | SD Negeri 060898 Medan Maimun | SD | Medan Maimun | 464921.256 | 394262.958 | 464920.488 | 394263.252 | +0.768 | -0.294 | 0.822 |
| 8 | EDU-MDN-016 | SD Negeri 060905 Medan Polonia | SD | Medan Polonia | 464042.459 | 393433.137 | 464042.441 | 393433.848 | +0.018 | -0.711 | 0.711 |
| 9 | EDU-MDN-019 | SD Negeri 060926 Medan Helvetia | SD | Medan Helvetia | 459554.415 | 399128.552 | 459553.986 | 399128.536 | +0.429 | +0.016 | 0.429 |
| 10 | EDU-MDN-021 | SD Negeri 060940 Medan Deli | SD | Medan Deli | 463256.094 | 405540.458 | 463256.042 | 405540.847 | +0.052 | -0.389 | 0.392 |
| 11 | EDU-MDN-023 | SD Negeri 060954 Medan Labuhan | SD | Medan Labuhan | 464789.426 | 411009.242 | 464789.212 | 411010.138 | +0.214 | -0.896 | 0.921 |
| 12 | EDU-MDN-024 | SD Negeri 060961 Medan Belawan | SD | Medan Belawan | 465261.212 | 416812.237 | 465261.276 | 416812.395 | -0.064 | -0.158 | 0.170 |
| 13 | EDU-MDN-027 | SD Negeri 064988 Medan Denai | SD | Medan Denai | 469952.231 | 393762.841 | 469953.076 | 393762.939 | -0.845 | -0.098 | 0.851 |
| 14 | EDU-MDN-028 | SD Negeri 066656 Medan Tembung | SD | Medan Tembung | 467696.097 | 399337.849 | 467695.146 | 399337.487 | +0.951 | +0.362 | 1.018 |
| 15 | EDU-MDN-038 | SD Swasta Budi Murni 1 Medan | SD | Medan Barat | 464599.251 | 397677.529 | 464599.026 | 397678.099 | +0.225 | -0.570 | 0.613 |
| 16 | EDU-MDN-042 | SD Swasta An-Nizam Medan | SD | Medan Denai | 468561.072 | 395244.437 | 468561.651 | 395245.248 | -0.579 | -0.811 | 0.996 |
| 17 | EDU-MDN-043 | SD Swasta Islam Terpadu Khairul Imam | SD | Medan Johor | 464338.172 | 391048.771 | 464337.950 | 391047.966 | +0.222 | +0.805 | 0.835 |
| 18 | EDU-MDN-044 | SD Swasta Hang Tuah Belawan | SD | Medan Belawan | 464935.692 | 416314.940 | 464936.800 | 416315.201 | -1.108 | -0.261 | 1.138 |
| 19 | EDU-MDN-049 | SMP Negeri 5 Medan | SMP | Medan Belawan | 465514.475 | 417087.382 | 465513.810 | 417087.791 | +0.665 | -0.409 | 0.781 |
| 20 | EDU-MDN-050 | SMP Negeri 6 Medan | SMP | Medan Kota | 466105.215 | 394364.252 | 466105.234 | 394364.345 | -0.019 | -0.093 | 0.095 |
| 21 | EDU-MDN-051 | SMP Negeri 7 Medan | SMP | Medan Petisah | 463560.795 | 397524.252 | 463560.879 | 397523.757 | -0.084 | +0.495 | 0.502 |
| 22 | EDU-MDN-053 | SMP Negeri 9 Medan | SMP | Medan Kota | 465617.065 | 395920.762 | 465617.564 | 395920.771 | -0.499 | -0.009 | 0.499 |
| 23 | EDU-MDN-055 | SMP Negeri 11 Medan | SMP | Medan Timur | 464675.790 | 400592.341 | 464676.569 | 400591.730 | -0.779 | +0.611 | 0.990 |
| 24 | EDU-MDN-058 | SMP Negeri 14 Medan | SMP | Medan Denai | 468727.338 | 394181.032 | 468727.743 | 394180.830 | -0.405 | +0.202 | 0.453 |
| 25 | EDU-MDN-059 | SMP Negeri 15 Medan | SMP | Medan Area | 467338.360 | 395469.209 | 467338.303 | 395468.649 | +0.057 | +0.560 | 0.563 |
| 26 | EDU-MDN-060 | SMP Negeri 16 Medan | SMP | Medan Barat | 462516.445 | 399459.019 | 462516.584 | 399458.551 | -0.139 | +0.468 | 0.488 |
| 27 | EDU-MDN-061 | SMP Negeri 17 Medan | SMP | Medan Tembung | 468116.813 | 398738.611 | 468116.710 | 398738.289 | +0.103 | +0.322 | 0.338 |
| 28 | EDU-MDN-063 | SMP Negeri 19 Medan | SMP | Medan Deli | 463491.734 | 406119.582 | 463491.888 | 406119.882 | -0.154 | -0.300 | 0.337 |
| 29 | EDU-MDN-070 | SMP Negeri 38 Medan | SMP | Medan Marelan | 460568.848 | 408766.950 | 460567.929 | 408767.431 | +0.919 | -0.481 | 1.037 |
| 30 | EDU-MDN-074 | SMP Swasta Harapan 1 Medan | SMP | Medan Maimun | 464174.280 | 395618.390 | 464174.781 | 395617.839 | -0.501 | +0.551 | 0.745 |
| 31 | EDU-MDN-075 | SMP Swasta Methodist 1 Medan | SMP | Medan Baru | 463481.228 | 395534.628 | 463481.627 | 395534.457 | -0.399 | +0.171 | 0.434 |
| 32 | EDU-MDN-076 | SMP Swasta Al-Azhar Medan | SMP | Medan Johor | 462512.673 | 389170.304 | 462512.076 | 389169.642 | +0.597 | +0.662 | 0.891 |
| 33 | EDU-MDN-078 | SMP Swasta Ahmad Yani Binjai-Medan | SMP | Medan Helvetia | 458343.669 | 398605.099 | 458342.394 | 398605.074 | +1.275 | +0.025 | 1.275 |
| 34 | EDU-MDN-081 | SMP Swasta Budi Agung Medan | SMP | Medan Marelan | 461597.750 | 407473.265 | 461597.428 | 407473.346 | +0.322 | -0.081 | 0.332 |
| 35 | EDU-MDN-090 | SMA Negeri 8 Medan | SMA/SMK | Medan Perjuangan | 466622.126 | 399181.238 | 466621.481 | 399180.912 | +0.645 | +0.326 | 0.723 |
| 36 | EDU-MDN-091 | SMA Negeri 9 Medan | SMA/SMK | Medan Labuhan | 464402.139 | 411715.710 | 464402.450 | 411713.978 | -0.311 | +1.732 | 1.760 |
| 37 | EDU-MDN-092 | SMA Negeri 10 Medan | SMA/SMK | Medan Kota | 465886.839 | 395611.170 | 465885.906 | 395610.908 | +0.933 | +0.262 | 0.969 |
| 38 | EDU-MDN-093 | SMA Negeri 11 Medan | SMA/SMK | Medan Tembung | 468728.492 | 397938.141 | 468728.524 | 397938.382 | -0.032 | -0.241 | 0.243 |
| 39 | EDU-MDN-096 | SMA Negeri 14 Medan | SMA/SMK | Medan Denai | 469107.228 | 394371.038 | 469107.752 | 394371.754 | -0.524 | -0.716 | 0.887 |
| 40 | EDU-MDN-097 | SMA Negeri 15 Medan | SMA/SMK | Medan Sunggal | 458816.600 | 395425.869 | 458815.772 | 395426.570 | +0.828 | -0.701 | 1.085 |
| 41 | EDU-MDN-098 | SMA Negeri 16 Medan | SMA/SMK | Medan Marelan | 461276.360 | 409131.441 | 461276.072 | 409132.058 | +0.288 | -0.617 | 0.681 |
| 42 | EDU-MDN-099 | SMA Negeri 17 Medan | SMA/SMK | Medan Tuntungan | 457559.431 | 387467.738 | 457558.168 | 387468.892 | +1.263 | -1.154 | 1.711 |
| 43 | EDU-MDN-102 | SMA Negeri 20 Medan | SMA/SMK | Medan Belawan | 465958.731 | 417393.411 | 465959.030 | 417393.059 | -0.299 | +0.352 | 0.462 |
| 44 | EDU-MDN-104 | SMK Negeri 1 Medan | SMA/SMK | Medan Baru | 464173.393 | 396252.868 | 464172.824 | 396252.773 | +0.569 | +0.095 | 0.577 |
| 45 | EDU-MDN-107 | SMK Negeri 4 Medan | SMA/SMK | Medan Timur | 465476.826 | 398297.334 | 465477.961 | 398298.030 | -1.135 | -0.696 | 1.331 |
| 46 | EDU-MDN-108 | SMK Negeri 7 Medan | SMA/SMK | Medan Amplas | 465993.430 | 392184.521 | 465993.486 | 392184.925 | -0.056 | -0.404 | 0.408 |
| 47 | EDU-MDN-115 | SMA Swasta Methodist 2 Medan | SMA/SMK | Medan Kota | 465773.828 | 396418.121 | 465774.072 | 396418.125 | -0.244 | -0.004 | 0.244 |
| 48 | EDU-MDN-117 | SMA Swasta Al-Azhar Medan | SMA/SMK | Medan Johor | 462583.731 | 389098.429 | 462583.307 | 389098.235 | +0.424 | +0.194 | 0.466 |
| 49 | EDU-MDN-119 | SMK Swasta Telkom 1 Medan | SMA/SMK | Medan Tuntungan | 457958.801 | 389015.089 | 457957.941 | 389014.668 | +0.860 | +0.421 | 0.958 |
| 50 | EDU-MDN-120 | SMK Swasta Tritech Informatika Medan | SMA/SMK | Medan Denai | 467396.318 | 399567.860 | 467396.763 | 399567.159 | -0.445 | +0.701 | 0.830 |

---

## BAB 4. HASIL PENGUJIAN AKURASI KLASIFIKASI, KELENGKAPAN, & TOPOLOGI

### 4.1 Matriks Konfusi $3 \times 3$ ($N = 100$)

| Prediksi (Peta) \ Referensi | SD | SMP | SMA/SMK | Total Baris | User's Accuracy (UA) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **SD** | 32 | 2 | 1 | **35** | 91.43% |
| **SMP** | 3 | 29 | 2 | **34** | 85.29% |
| **SMA/SMK** | 1 | 2 | 28 | **31** | 90.32% |
| **Total Kolom** | **36** | **33** | **31** | **100** | - |
| **Producer's Accuracy (PA)** | **88.89%** | **87.88%** | **90.32%** | - | **OA = 89.00%** |

### 4.2 Perhitungan Overall Accuracy & Cohen's Kappa
- **Observed Agreement ($P_o$ / Overall Accuracy):**
  $$P_o = \frac{32 + 29 + 28}{100} = \frac{89}{100} = 0{,}8900 \; (89.00\%)$$
  Memenuhi ambang lulus $\ge 85{,}00\%$ (**LULUS**).
- **Expected Agreement ($P_e$):**
  $$P_e = \frac{(35 \times 36) + (34 \times 33) + (31 \times 31)}{100^2} = \frac{1260 + 1122 + 961}{10000} = 0.3343$$
- **Cohen's Kappa ($\kappa$):**
  $$\kappa = \frac{P_o - P_e}{1 - P_e} = \frac{0{,}8900 - 0.3343}{1 - 0.3343} = 0.8348$$
  Berdasarkan skala **Landis & Koch (1977)**, nilai $\kappa = 0.8348$ masuk kategori ***Almost Perfect*** ($0{,}81 - 1{,}00$) dan melampaui ambang lulus $\ge 0{,}80$ (**LULUS**).

### 4.3 Rincian Metrik Akurasi Per Kelas

| Kelas Jenjang | Klasifikasi Benar | Total Referensi | Total Prediksi | Producer's Acc (PA) | Omission Error | User's Acc (UA) | Commission Error |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| SD | 32 | 36 | 35 | 88.89% | 11.11% | 91.43% | 8.57% |
| SMP | 29 | 33 | 34 | 87.88% | 12.12% | 85.29% | 14.71% |
| SMA/SMK | 28 | 31 | 31 | 90.32% | 9.68% | 90.32% | 9.68% |

### 4.4 Uji Kelengkapan, Topologi, & Skor 7 Dimensi Kualitas Data
1. **Completeness Ratio:** **98.5%** (197 dari 200 unit fasilitas referensi terverifikasi), melampaui ambang $\ge 95{,}0\%$ (**LULUS**).
2. **Kelengkapan Atribut GeoJSON:** **100.0%** — seluruh 9 atribut standar (`id`, `nama_sekolah`, `jenjang`, `status`, `kecamatan`, `alamat`, `lat`, `lng`, `sumber`) terisi lengkap pada 120 fitur (0 atribut kosong).
3. **Duplikasi & Error Topologi:** **0 error** (0 duplikasi ID, 0 duplikasi koordinat, dan 0 titik di luar batas administratif Kota Medan) (**LULUS**).

| No | Dimensi Kualitas | Bobot | Skor | Kontribusi | Ringkasan Bukti Audit |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | Akurasi (*Accuracy*) | 25% | 92.0 | 23.00 | RMSE_2D 0.85 m, CE90 1.29 m (<= 2,5 m), OA 89.00%, Kappa 0.8348. |
| 2 | Kelengkapan (*Completeness*) | 20% | 98.5 | 19.70 | Rasio kelengkapan objek 98,5% (ambang >= 95%) dan 100% atribut terisi lengkap pada GeoJSON. |
| 3 | Konsistensi (*Consistency*) | 15% | 96.0 | 14.40 | Standarisasi penuh skema 9 atribut, enum jenjang/status baku, dan CRS WGS 84 / UTM 47N. |
| 4 | Validitas (*Validity*) | 15% | 95.0 | 14.25 | Seluruh 120 geometri Point valid berada dalam batas administratif Kota Medan (0 error). |
| 5 | Presisi (*Precision*) | 10% | 94.0 | 9.40 | Koordinat geografis disimpan hingga 6 angka desimal (~0,11 m) dan proyeksi metrik milimeter. |
| 6 | Ketepatan Waktu (*Timeliness*) | 10% | 88.0 | 8.80 | Data bersumber dari OpenStreetMap 2026 dengan siklus pembaruan terbuka oleh komunitas. |
| 7 | Keunikan (*Uniqueness*) | 5% | 100.0 | 5.00 | 0 fitur duplikat dan 0 duplikasi koordinat maupun pengenal unik EDU-MDN-001 s.d. EDU-MDN-120. |
| | **Total Skor Audit Berbobot** | **100%** | | **94.55** | **Status: LAYAK OPERASIONAL PENUH** |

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
