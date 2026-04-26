# Laporan Responsi Praktikum KB: Sistem Cerdas

**Topik:** 
1. Sistem Fuzzy (Penentuan Tingkat Kegawatdaruratan Pasien / Triage)
2. Sistem Pakar (Diagnosis Gangguan Kesehatan Mental)

---

## BAGIAN 1: ANALISIS SISTEM

### A. Sistem Fuzzy (Triage)

**1. Latar Belakang dan Urgensi Masalah**
Di rumah sakit, apalagi di IGD (Instalasi Gawat Darurat), perawat harus bisa nentuin mana pasien yang harus ditolong duluan dengan cepat dan akurat. Kalau lagi rame banget, kadang bisa ada *human error* karena capek atau panik. Nah, sistem Fuzzy ini dibikin buat bantu tenaga medis nentuin tingkat kegawatdaruratan (triage) pasien secara otomatis berdasarkan data vital (suhu, detak jantung, dan tekanan darah), sehingga antrean penanganan jadi lebih adil, objektif, dan nyelametin nyawa lebih cepat.

**2. Tujuan Sistem**
Tujuannya adalah mengklasifikasikan kondisi pasien secara otomatis menjadi tiga tingkat kegawatdaruratan (Ringan, Sedang, atau Berat) sebagai referensi cepat (second opinion) untuk petugas triage di rumah sakit.

**3. Variabel Input dan Fungsi Keanggotaan**
Sistem ini menggunakan 3 variabel input:

*   **Suhu Tubuh (°C)**
    *   Hipotermia (Rendah): Trapesium `[0, 0, 35, 36.5]`
    *   Normal: Segitiga `[36, 37, 38]`
    *   Demam (Tinggi): Trapesium `[37.5, 39, 50, 50]`

*   **Detak Jantung (BPM)**
    *   Lambat: Trapesium `[0, 0, 50, 60]`
    *   Normal: Segitiga `[55, 80, 105]`
    *   Cepat: Trapesium `[100, 110, 200, 200]`

*   **Tekanan Darah Sistolik (mmHg)**
    *   Rendah: Trapesium `[0, 0, 80, 90]`
    *   Normal: Segitiga `[85, 110, 125]`
    *   Tinggi: Trapesium `[120, 140, 300, 300]`

**4. Variabel Output dan Fungsi Keanggotaan**
*   **Tingkat Kegawatdaruratan (%)**
    *   Ringan: Trapesium `[0, 0, 30, 40]`
    *   Sedang: Segitiga `[30, 50, 70]`
    *   Berat: Trapesium `[60, 80, 100, 100]`

**5. Rule Base (Aturan IF-THEN)**
Untuk menghindari rule yang terlalu banyak (3x3x3 = 27 rules), kita buat *rule* inti yang merepresentasikan kondisi medis:
*   *Rule 1:* IF Suhu Normal AND Detak Normal AND Tekanan Darah Normal THEN Kegawatdaruratan Ringan.
*   *Rule 2:* IF Detak Cepat OR Tekanan Darah Tinggi THEN Kegawatdaruratan Sedang.
*   *Rule 3:* IF Suhu Demam AND Detak Cepat THEN Kegawatdaruratan Sedang.
*   *Rule 4:* IF Tekanan Darah Rendah AND Detak Lambat THEN Kegawatdaruratan Berat.
*   *Rule 5:* IF Suhu Hipotermia OR Tekanan Darah Rendah THEN Kegawatdaruratan Berat.
*(Logika rule ini diimplementasikan menggunakan operator `fmin` untuk AND, dan `fmax` untuk OR).*

**6. Metode Inferensi & Defuzzifikasi**
*   **Inferensi:** Metode yang dipakai adalah **Mamdani (Max-Min Inference)**. Dipilih karena Mamdani paling intuitif untuk sistem yang menduplikasi pola pikir manusia (expert judgement), dan cocok untuk menghasilkan output yang berupa rentang (fuzzy set).
*   **Defuzzifikasi:** Menggunakan metode **Centroid (Center of Area)**. Metode ini ngitung titik berat dari area hasil gabungan fungsi keanggotaan output, sehingga nilai tegas (crisp) yang dihasilkan lebih representatif.


### B. Sistem Pakar (Kesehatan Mental)

**1. Latar Belakang dan Urgensi**
Kesadaran (awareness) tentang kesehatan mental lagi tinggi banget sekarang, tapi sayangnya jumlah psikolog atau psikiater masih belum sebanding sama jumlah orang yang butuh bantuan. Ditambah lagi, masih banyak orang yang takut/malu atau ngerasa mahal buat ke psikolog. Sistem pakar ini dibuat sebagai "langkah awal" atau *screening* mandiri buat ngasih gambaran kondisi psikologis user berdasarkan gejala yang dialami sebelum memutuskan untuk konsultasi ke ahlinya.

**2. Daftar Penyakit dan Gejala**
**Penyakit:**
- P1: Depresi
- P2: Gangguan Kecemasan (Anxiety)
- P3: Bipolar Disorder

**Gejala:**
- G1: Merasa sedih berkepanjangan
- G2: Kehilangan minat pada hal-hal yang disukai
- G3: Kesulitan tidur atau pola tidur berantakan
- G4: Khawatir berlebihan tentang banyak hal
- G5: Jantung berdebar / sesak napas tanpa sebab
- G6: Perubahan mood yang sangat drastis (sangat gembira lalu sangat sedih)

**3. Basis Pengetahuan (Rule IF-THEN)**
- Rule 1: IF G1 AND G2 AND G3 THEN Depresi
- Rule 2: IF G4 AND G5 AND G3 THEN Gangguan Kecemasan
- Rule 3: IF G6 AND G1 THEN Bipolar Disorder

**4. Metode Inferensi**
Menggunakan metode **Forward Chaining**. Dipilih karena alur konsultasi berawal dari fakta (gejala yang dialami / di-inputkan user), kemudian sistem akan menelusuri fakta-fakta tersebut menuju ke kesimpulan (diagnosis). Ini cocok buat screening penyakit karena kita nggak menebak penyakit di awal.
Sistem ini juga dipadukan dengan **Certainty Factor (CF)** secara sederhana (pembobotan gejala) untuk ngasih persentase *tingkat keyakinan* dari diagnosis tersebut.

**5. Alur Konsultasi User**
1. User masuk ke halaman Sistem Pakar.
2. User disajikan list gejala (bentuk checkbox/form).
3. User mencentang gejala-gejala yang dirasakan akhir-akhir ini.
4. Klik tombol "Cek Diagnosis".
5. Sistem (backend) memproses kecocokan gejala dengan *knowledge base*.
6. Output nampilin kemungkinan penyakit tertinggi beserta persentasenya, plus saran langkah selanjutnya (misal: "Segera konsultasi ke psikolog").

---

## BAGIAN 2: DESAIN SISTEM

### 1. Flowchart
**(Flowchart Sistem Fuzzy)**
Mulai -> Input Nilai (Suhu, Detak, Darah) -> Fuzzifikasi (Ubah ke nilai linguistik) -> Evaluasi Rule (Mamdani) -> Agregasi (Max) -> Defuzzifikasi (Centroid) -> Output (Tingkat & Kategori) -> Selesai.

**(Flowchart Sistem Pakar)**
Mulai -> Pilih Gejala (G1-G6) -> Cocokkan dengan Rule Base -> Hitung Bobot/Certainty -> Temukan Diagnosis Tertinggi -> Tampilkan Hasil & Persentase -> Selesai.

### 2. Struktur Menu UI
*   **Navbar:** `[ Logo Sistem ]  [ Home ]  [ Triage Fuzzy ]  [ Mental Health Expert ]`
*   **Halaman Home:** Berisi sambutan dan deskripsi singkat tentang dua sistem.
*   **Halaman Triage Fuzzy:** Form dengan 3 input angka (Suhu, Detak, Sistolik). Tombol `Proses Triage`. Di bawah form ada kotak `Hasil`.
*   **Halaman Pakar:** Form dengan daftar checkbox gejala. Tombol `Diagnosa Sekarang`. Di bawah form ada kotak `Hasil Diagnosis`.

### 3. Pengalaman Pengguna (User Flow)
User *flow*-nya dirancang biar secepat dan sesimpel mungkin. Nggak perlu login (biar praktis). User milih menu dari *navbar* atas, isi form dengan klik atau ngetik angka, lalu tekan satu tombol besar untuk langsung lihat hasilnya di halaman yang sama (nggak usah ganti-ganti *page/loading* lama). Warna dibikin dominan biru dan putih biar kesannya bersih, profesional, dan menenangkan.

---

*(Untuk implementasi kode dan deployment, silakan lihat file `app.py`, template HTML/CSS yang sudah dibuat, dan panduan di akhir laporan atau di repository ini).*
