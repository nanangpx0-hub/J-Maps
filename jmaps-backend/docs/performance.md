# 🚀 Praktik Terbaik & Optimasi Performa (Performance Tuning)

Untuk menjamin kelancaran sistem Sensus Ekonomi 2026 yang akan menampung hingga ratusan ribu observasi spasial dan kueri berat, pengembang aplikasi ini diwajibkan mengikuti kaidah *best practice* berikut.

---

## 1. Indeks Database Spasial (PostGIS GIST)
Fungsi _Geofencing_ (`ST_Contains`, dll) sangat membebani komputasi CPU jika database harus memindai (*Scan*) tabel `entri_sensus` baris demi baris, apalagi saat berhadapan dengan poligon presisi tinggi.

**Solusi:**
Selalu pastikan Anda membuat indeks spasial `GIST` pada kolom koneksi geometri, baik pada tabel Blok Sensus (Wilker) maupun data koordinat mentah entri.
```sql
CREATE INDEX idx_geom_wilayah_kerja ON wilayah_kerja USING GIST(geom);
CREATE INDEX idx_koordinat_entri ON entri_sensus USING GIST(koordinat_baru);
```

## 2. Kueri N+1 pada Penggunaan Endpoint (Backend)
Saat mengembangkan portal Monitor CAPI *(FilamentPHP atau View standar)*, hindari penggunaan pemanggilan rekursif (*lazy loading*) relasi Eloquent dalam struktur _Loop_.
Contohnya, jika Anda perlu memuat daftar Entri Sensus dan melihat nama Enumerator yang bertugas:

**Dilarang ❌**
```php
$data_sensus = EntriSensus::all(); // 1 Query Dasar
foreach ($data_sensus as $data) {
    echo $data->user->name; // Memicu RATUSAN Query tambahan!
}
```

**Bagus ✔️ (Eager Loading)**
```php
$data_sensus = EntriSensus::with('user')->get(); // Di-'join' menjadi hanya 2 Query cerdas.
foreach ($data_sensus as $data) {
    echo $data->user->name; 
}
```

## 3. Sinkronisasi CAPI Massal
Ketika mode luring (offline) CAPI dinyalakan dan HP terkoneksi sinyal, petugas mungkin akan mengirim (`request payload`) ratusan titik kuesioner ke Backend secara serentak.
**Solusi:**
Di dalam pengontrol (`CapiSyncController`), **gunakan SQL Transactions (`DB::beginTransaction()`) bersama dengan skema Mass-Insert**. Ini mengurangi tekanan koneksi socket database dari ribuan request menjadi 1 siklus memori yang *atomic* dan sangat cepat.

## 4. Efisiensi Pencarian KBLI (Backend / Frontend)
Operasi pencarian berbasis asimetris teks (*LIKE %Tani%*) pada 12.000+ baris deskripsi KBLI sering memakan waktu >2 detik.
**Solusi:**
Gunakan arsitektur _Natural Language Processing (NLP)_ sejenis Meilisearch dan kombinasikan dengan Postgree `pg_trgm` (*Trigram Indices*). Ini akan membuat pencarian "Tani Padi" langsung menebak indeks *fuzzy* ke "Pertanian Padi Inbrida" (KBLI: 01112) dalam sekejap tanpa memberatkan memori *instance* Web Server.

---

## 5. Pengolahan Data Luring Klasik J-MAPS (`app_peta.py`)
Meningkatkan batasan kapasitas *multi-thread processing* di program *desktop backend-helper* (Python).

*   **Hindari Memori Berlebih (OOM):** `ProcessPoolExecutor` di Python menyalin ruang memori OS. Alokasikan jumlah maks *Worker* mentok pada setengah dari inti Prosesor PC BPS Anda. Jangan di-*max-out* ke 100% Core bila tak ingin O.S. Windows Anda nge-*freeze* saat mengonversi 16,000 Peta secara paralel.
*   **Penyimpanan Solid State:** Konversi *image Tesseract OCR* J-MAPS berporos kuat pada I/O disk. Pindahkan skrip eksekusi dan destinasi foldernya ke dalam **SSD NVMe** ali-alih menggunakan Flashdisk / Hard Disk eksternal 5400rpm. Operasi `cv2.imwrite` pada HDD lambat menyabot kinerja *Concurrency* Python.
