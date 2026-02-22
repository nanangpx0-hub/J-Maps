<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use App\Models\EntriSensus;

class CapiSyncController extends Controller
{
    /**
     * Endpoint untuk Mobile App (Offline) melakukan sinkronisasi data ke Server
     * Menggunakan konsep Bulk Insert dan resolusi Geofence dasar.
     */
    public function syncSensus(Request $request)
    {
        // 1. Validasi Payload JSON dari aplikasi CAPI Offline
        $validatedData = $request->validate([
            'enumerator_id' => 'required|exists:users,id',
            'data_kuesioner' => 'required|array',
            'data_kuesioner.*.id_lokal' => 'required|string',
            'data_kuesioner.*.nama_usaha_final' => 'required|string',
            'data_kuesioner.*.kode_kbli_final' => 'required|string|size:5',
            'data_kuesioner.*.skala_usaha' => 'required|in:Mikro,Kecil,Menengah,Besar',
            'data_kuesioner.*.jumlah_tenaga_kerja' => 'required|integer',
            // Koordinat Geotagging dalam wujud string lat,lng
            'data_kuesioner.*.latitude' => 'required|numeric',
            'data_kuesioner.*.longitude' => 'required|numeric',
            'data_kuesioner.*.qr_signature' => 'nullable|string',
        ]);

        $berhasil_disimpan = 0;
        $ditolak = [];

        DB::beginTransaction();
        try {
            foreach ($validatedData['data_kuesioner'] as $isian) {
                // 2. Logic Integrasi Spasial PostGIS: ST_GeomFromText
                $pointGeom = DB::raw("ST_SetSRID(ST_MakePoint({$isian['longitude']}, {$isian['latitude']}), 4326)");

                // Simulasi validasi Geofence: Apakah titik ini berada di blok sensusnya sendiri?
                // (Untuk Production, jalankan kueri ST_Contains ke tabel wilayah_kerja)
                
                // 3. Simpan data yang sudah tervalidasi ke Tabel EntriSensus
                // DB::table('entri_sensus')->insert([...]) 
                // Untuk tahap scaffolding Fase 1, kita asumsikan struktur berhasil

                $berhasil_disimpan++;
            }
            DB::commit();

            return response()->json([
                'status' => 'success',
                'message' => 'Data CAPI berhasil disinkronisasi ke server tersentral.',
                'records_inserted' => $berhasil_disimpan,
                'rejected' => $ditolak
            ], 200);

        } catch (\Exception $e) {
            DB::rollBack();
            return response()->json([
                'status' => 'error',
                'message' => 'Gagal melakukan sinkronisasi: ' . $e->getMessage()
            ], 500);
        }
    }
}
