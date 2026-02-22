# 🗺️ J-MAPS Backend System (SE2026 Edition)

Selamat datang di repositori utama pengembangan **J-MAPS Backend**, arsitektur inti dari Sistem Pemetaan Digital Terpadu Sensus Ekonomi 2026 BPS Kabupaten Jember. Sistem ini mentransformasi aplikasi ekstraksi pemetaan lokal berbasis Python menjadi ekosistem *Enterprise Client-Server* (Web & Mobile CAPI).

![Arsitektur J-MAPS](https://via.placeholder.com/800x400.png?text=J-MAPS+Architecture+Diagram)
> *Placeholder: Silakan masukkan gambar rancangan sistem/diagram jaringan di sini.*

---

## 📑 Daftar Isi
1. [Prasyarat Sistem (Prerequisites)](#1-prasyarat-sistem-prerequisites)
2. [Instalasi & Konfigurasi Lingkungan (Setup)](#2-instalasi--konfigurasi-lingkungan-setup)
3. [Arsitektur Sistem](#3-arsitektur-sistem)
4. [Skema Database (ERD) & Migrasi](#4-skema-database-erd--migrasi)
5. [Contoh Kode / Use Case Umum](#5-contoh-kode--use-case-umum)
6. [Panduan Berkontribusi (Contributing)](#6-panduan-berkontribusi-contributing)
7. [Changelog](#7-changelog)
8. [Dokumentasi Lanjutan](#8-dokumentasi-lanjutan)

---

## 1. Prasyarat Sistem (Prerequisites)
Pastikan lingkungan server atau mesin developer Anda memenuhi kebutuhan minimum berikut:
*   **Sistem Operasi:** Linux (Ubuntu 22.04 LTS direkomendasikan untuk Server) / Windows 10+ (via WSL2/Docker)
*   **Bahasa Pemrograman:** PHP `^8.2` (dengan ekstensi `pdo_pgsql`, `mbstring`, `curl`, `dom`, `gd`, `zip`)
*   **Manajer Paket:** Composer `^2.5`
*   **Database:** PostgreSQL `^15.0`
*   **Ekstensi Spasial:** PostGIS `^3.3` (Wajib terpasang di dalam instance PostgreSQL)

---

## 2. Instalasi & Konfigurasi Lingkungan (Setup)
Berikut adalah instruksi dasar untuk membangkitkan *environtment* *Local Development*:

```bash
# 1. Klon repositori
git clone https://github.com/bps-jember/jmaps-backend.git
cd jmaps-backend

# 2. Instalasi dependensi (tanpa flag --no-dev pada mode dev)
composer install

# 3. Salin file konfigurasi env
cp .env.example .env

# 4. Generate Kunci Aplikasi Laravel
php artisan key:generate
```

### Konfigurasi `.env`
Buka file `.env` Anda dan sesuaikan baris *Database* menjadi driver `pgsql`:
```env
DB_CONNECTION=pgsql
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=jmaps_se2026
DB_USERNAME=postgres
DB_PASSWORD=rahasia
```

**Migrasi Awal:**
Jalankan migrasi yang memuat pembuatan PostGIS Spasial tabel:
```bash
php artisan migrate:fresh --seed
```

### Instalasi Desktop Worker (Tesseract OCR & Python)
Aplikasi geoprocessing (`app_peta.py`) membutuhkan Tesseract OCR untuk mengekstrak teks dari citra/gambar peta.

**Persyaratan Sistem:**
- OS: Windows 10/11 (64-bit)
- Python 3.8+
- RAM: Minimal 4GB

**1. Unduh Tesseract OCR:**
Anda dapat mengunduh installer aplikasi Tesseract OCR melalui tautan Google Drive berikut:
👉 [Download Tesseract OCR](https://drive.google.com/drive/folders/1xq86QSnJ7ngu0iyMugQqNsJzrVolhuOC?usp=sharing)

**2. Langkah Instalasi Tesseract:**
- Jalankan file installer yang telah diunduh.
- Ikuti petunjuk instalasi di layar (disarankan path default: `C:\Program Files\Tesseract-OCR`).
- Jika Anda butuh bahasa spesifik, pastikan komponen *Additional language data* tercentang.
- Tambahkan direktori instalasi Tesseract ke *Environment Variables* (`PATH`) pada sistem Windows Anda.

**3. Unduh Paket Python:**
Paket Python terkait (termasuk PyTesseract dan dependensinya) bisa diunduh via Google Drive:
👉 [Download Paket Python](https://drive.google.com/drive/folders/1OsJFvYnCcR10AVq2JVTk9d15AHIAJvA4?usp=sharing)
- Instal modul dari arsip tersebut menggunakan `pip`, atau melalui virtual environment proyek.

**4. Verifikasi Instalasi:**
Buka Command Prompt / PowerShell, lalu ketik perintah berikut:
```bash
tesseract --version
```
Jika sukses, versi dari Tesseract yang terinstal akan muncul.

**5. Contoh Penggunaan Dasar:**
Di dalam `app_peta.py` (atau skrip uji coba), penggunaannya tampak seperti berikut:
```python
import pytesseract
from PIL import Image

# Jika Tesseract belum terdaftar di PATH, tentukan letak eksekusi secara eksplisit:
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Ekstraksi teks dari suatu gambar:
img_path = 'sampel_peta.jpg'
hasil_teks = pytesseract.image_to_string(Image.open(img_path))
print("Teks tergali:", hasil_teks)
```

---

## 3. Arsitektur Sistem

Sistem J-MAPS modern menggunakan pola arsitektur **MVC (Model-View-Controller)** tersentral dengan dukungan *Microservices* untuk pengolahan pasca-lapangan.

### Struktur Alur Data (Data Flow)
1.  **Mobile CAPI (Enumerator):** Bekerja menggunakan model *Offline-First* (SQLite lokal). Ketika koordinat dikumpulkan secara *blank-spot*, data tertahan. Saat mendeteksi internet, CAPI mengirim payload JSON utuh ke API Server via otentikasi Bearer Token (JWT).
2.  **API Server (Laravel):** Rute pada `routes/api.php` memverifikasi payload, mengubah koordinat mentah GPS menjadi *Geometry/Point* ber-standar SRID 4326 PostGIS, mengecek validitas batas *geofencing* (Poligon Wilker CAPI), dan memasukkannya ke RDBMS utama.
3.  **Visualisasi Web (FilamentPHP):** Mengonsumsi data geospasial melalui *Leaflet.js* untuk ditampilkan di panel monitoring dashboard pengawas pusat.
4.  **Desktop Worker (Geoprocessing):** Aplikasi Python berumur panjang (`app_peta.py`) mengakses database langsung / via API *Internal* untuk memotong peta berdasarkan titik yang dikumpulkan.

### Struktur Pola Folder Spesifik
*   `app/Models/` -> Menyimpan pemetaan tabel (terutama `EntriSensus` dan `WilayahKerja` berspatio PostGIS)
*   `app/Http/Controllers/Api/` -> Endpoint gerbang komunikasi dengan *Mobile app* (ex: `CapiSyncController`)
*   `database/migrations/` -> Perintah DDL komprehensif, mulai dari ekstensi `CREATE EXTENSION postgis` hingga definisi SRID tabel spasial.

---

## 4. Skema Database (ERD) & Migrasi
Database diselaraskan untuk kebutuhan identifikasi, georeferencing, & referensi terpusat *(KBLI 2025)*.

1.  **`users`**: Basis akun otentikasi sistem (Pencacah & Admin).
2.  **`wilayah_kerja`**: *(Spasial Polygon)* Mendefinisikan keliling poligon wewenang sebuah Blok Sensus. Digunakan untuk batas peringatan (geofence) pencacah.
3.  **`kbli_2025`**: Kamus data baku. Terpisah agar _autocomplete_ NLP bekerja pada skala tabel tanpa mengganggu kueri sensus.
4.  **`usaha_pra_list`**: Populasi awal sasaran (sebelum dikunjungi).
5.  **`entri_sensus`**: *(Spasial Point)* Tabel Raksasa hasil rekaman dari CAPI. Menyimpan koordinat presisi hasil *geotagging*, skala usaha, Base64 *Signature* pengesahan, dan tautan *Foreign Key* ke tabel KBLI, User, serta Wilayah Kerja.

---

## 5. Contoh Kode / Use Case Umum

### Validasi Spasial (Apakah titik GPS pencacah berada di wilayah kerjanya?)
Laravel menyediakan DB::raw untuk mengeksekusi Stored Procedure canggih PostGIS:
```php
public function checkGeofence($lat, $lng, $kode_bs) {
    // Mengecek apakah Point masuk ke Polygon suatu Blok Sensus
    $query = DB::select("
        SELECT ST_Contains(geom, ST_SetSRID(ST_MakePoint(?, ?), 4326)) AS is_inside
        FROM wilayah_kerja 
        WHERE kode_bs = ?
    ", [$lng, $lat, $kode_bs]);
    
    return $query[0]->is_inside ?? false;
}
```

### Video Fitur Singkat
> *[Video Demo Sinkronisasi Offline Aplikasi CAPI ke Server] - Sisipkan link YouTube unlisted BPS di sini.*

---

## 6. Panduan Berkontribusi (Contributing)
*   **Standar Penulisan:** Tuliskan *syntax* PHP berpedoman pada **PSR-12**. Jangan gunakan penamaan variabel asal; gunakan *camelCase* untuk properti obyek dan *snake_case* untuk *database/array keys*.
*   **Proses Branching (GitFlow):** Jangan mendesak (*push*) kode ke `main`. Selalu buat *branch* `feature/nama-fitur` atau `hotfix/perbaikan-bug`.
*   **Code Review:** Lakukan `Pull Request` kepada Developer Utama *(Sdr. Nanang Pamungkas)* sebelum menggabungkan. Pastikan telah mencantumkan baris `#TaskID` yang dikerjakan pada pesan *commit*.

---

## 7. Changelog
*   **v1.0.0 (Fase 1) - Feb 2026**
    *   *Initial Project Scaffolding* Laravel 11.
    *   Desain DDL PostgreSQL + PostGIS Migration terpasang.
    *   Setup CapiSync API rintisan untuk sistem CAPI Luring.
    *   Seeder Direktori `KBLI 2025` Dasar terinjeksi.

---

## 8. Dokumentasi Lanjutan
Untuk merapikan hierarki panduan yang masif, silakan kunjungi direktori `docs/` berikut:
*   [📖 Dokumentasi API Lengkap](docs/api.md) -> Rincian Endpoint CAPI sinkronisasi, Response Format, dll.
*   [🚀 Panduan Pemecahan Masalah (Troubleshooting)](docs/troubleshooting.md) -> Cek daftar error umum dan solusinya.
*   [⚡ Praktik Terbaik Performa & Optimasi](docs/performance.md) -> Tip membuat Database KBLI dan Poligon berjalan cepat.
