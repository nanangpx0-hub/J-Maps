# 📡 Dokumentasi API J-MAPS SE2026

Dokumen ini merinci format rute-rute *Application Programming Interface* (API) yang disediakan oleh Backend J-MAPS untuk mendukung operasional aplikasi CAPI (Mobile/PWA) Enumerator.

---

## Otentikasi (Bearer Token / JWT)
Setiap *request* yang dilakukan oleh Enumerator di lapangan ke server (kecuali Endpoint Login) **WAJIB** menyertakan *header* otorisasi:
`Authorization: Bearer <TOKEN_JWT_DI_SINI>`

---

## 1. Rute Sinkronisasi Sensus (CAPI Sync)

Endpoint paling krusial. Merupakan jalur untuk mengirimkan tumpukan (bulk) keranjang hasil wawancara dari HP secara *offline* ke server ketika mendapatkan sinyal kembali.

*   **URL Endpoint:** `/api/sync-sensus`
*   **Method HTTP:** `POST`
*   **Requirements:** Header `Content-Type: application/json`

### Parameter (Request Format)
Payload harus berbentuk array `data_kuesioner` berisikan JSON Object:
```json
{
  "enumerator_id": 15,
  "data_kuesioner": [
    {
      "id_lokal": "uuid_from_sqlite_1",
      "nama_usaha_final": "Warung Kopi Budiarto",
      "kode_kbli_final": "56303",
      "skala_usaha": "Mikro",
      "jumlah_tenaga_kerja": 2,
      "latitude": -8.17332,
      "longitude": 113.69871,
      "qr_signature": "Base64StringGG1a2b3..."
    }
  ]
}
```

### Respons Berhasil (200 OK)
```json
{
  "status": "success",
  "message": "Data CAPI berhasil disinkronisasi ke server tersentral.",
  "records_inserted": 1,
  "rejected": []
}
```

### Respons Gagal (422 Unprocessable Entity - Validasi)
Terjadi jika format tidak sesuai kriteria/tipe data.
```json
{
  "message": "The data_kuesioner.0.kode_kbli_final must be 5 characters.",
  "errors": {
    "data_kuesioner.0.kode_kbli_final": [
      "The KBLI code must be exactly 5 digits."
    ]
  }
}
```

---

## 2. Unduh Kamus KBLI 2025 (NLP)

Endpoint untuk mengambil referensi taksonomi aktivitas ekonomi BPS 2025.
*(Digunakan SQLite CAPI untuk modal pencarian lokal / Autocomplete tanpa sinyal)*

*   **URL Endpoint:** `/api/referensi/kbli2025`
*   **Method HTTP:** `GET`

### Respons API
```json
{
  "status": "success",
  "data": [
    {
      "kode_kbli": "01111",
      "deskripsi": "Pertanian Padi Hibrida",
      "kategori": "A"
    },
    {
      "kode_kbli": "56102",
      "deskripsi": "Warung Makan",
      "kategori": "I"
    }
  ]
}
```
*(Catatan: Rute KBLI sedang disiapkan, ini adalah draf spesifikasinya).*
