# 🛠️ Panduan Pemecahan Masalah (Troubleshooting)

Dokumen ini mendeskripsikan masalah-masalah teknis yang sering ditemui saat menjalankan komponen-komponen utama J-MAPS, baik di Backend (Laravel), Frontend CAPI, maupun utilitas Desktop.

---

## Masalah Database & Migrasi (Backend)

### 1. Pesan Error: `ERROR: type "geometry" does not exist`
**Penyebab:** Ekstensi PostGIS belum diaktifkan atau tidak tersedia di instalasi PostgreSQL Anda. 
**Solusi:**
Pastikan OS Anda sudah memasang PostGIS:
*   *Windows:* Gunakan StackBuilder untuk mendownload tipe spasial PostGIS.
*   *Ubuntu:* `sudo apt install postgis postgresql-15-postgis-3`
Kemudian di *SQL Client* jalankan manual: `CREATE EXTENSION postgis;` 

### 2. Pesan Error: `Uncaught Error: Class "App\Models\..." not found` saat Menjalankan Artisan
**Penyebab:** *Composer* gagal membangun ulang symlink *autoload* yang benar, seringkali akibat penghentian paksa.
**Solusi:**
```bash
composer dump-autoload
php artisan optimize:clear
```

---

## Masalah Sinkronisasi CAPI Mobile (Frontend)

### 3. Sinyal Tersedia Namun Sinkronisasi Gagal (Kode 422 Unprocessable Entity)
**Penyebab:** Format data isian enumerator tidak mematuhi skema JSON API. Terutama Panjang KBLI yang kurang dari 5 digit, atau format latitude/longitude diblokir sebagai `string` alih-alih angka desimal `float`.
**Solusi:**
Pastikan form reguler di CAPI (Flutter/PWA) menggunakan *Text Validation Controller* yang ketat sebelum payload dimasukkan ke SQLite lokal. Uji ulang format payload di Postman.

### 4. Koordinat Ditolak oleh Server (Geofencing Error)
**Penyebab:** Saat `CapiSyncController` memvalidasi lokasi wawancara, fungsi `ST_Contains()` mengembalikan nilai *False*. Artinya, titik GPS responden yang direkam enumerator berada di luar poligon Blok Sensus yang ditugaskan kepadanya.
**Solusi:** 
Cek keakuratan GPS ponsel (Gunakan mode akurasi tinggi). Jika memang lokasi responden bergeser dari peta BPS, diperlukan pengajuan persetujuan ke Supervisor lapangan (*Otorisasi Paksa* / Override Code).

---

## Masalah Utilitas Klasik / Pekerja Peta (Desktop `app_peta.py`)

### 5. `pytesseract.pytesseract.TesseractNotFoundError`
**Penyebab:** Engine Optical Character Recognition (Tesseract) tidak terinstal di sistem operasi Windows Anda.
**Solusi:**
Unduh dan pasang Tesseract OCR versi terbaru. Pastikan PATH di script J-MAPS sesuai:
```python
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### 6. Proses Ekstraksi Macet/Tiba-Tiba Crash pada Konkurensi (`ProcessPoolExecutor`)
**Penyebab:** Berkas PDF atau TIF mentah terlalu besar sehingga memori RAM kepenuhan (bocor). Python menutup *worker* untuk mengamankan OS.
**Solusi:**
Turunkan jumlah *worker* paralel di *Source Code* ke batasan spesifik jika RAM PC < 8GB:
Ubah `max_workers = os.cpu_count() or 4` menjadi `max_workers = 2`. Jangan memaksakan kinerja paralel maksimum pada *rig* minim spesifikasi.
