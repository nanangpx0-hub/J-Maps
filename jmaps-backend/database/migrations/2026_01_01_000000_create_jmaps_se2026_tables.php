<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Run the migrations.
     */
    public function up(): void
    {
        // Require PostGIS Extension on the DB
        DB::statement('CREATE EXTENSION IF NOT EXISTS postgis;');

        Schema::create('wilayah_kerja', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->string('kode_bs', 14)->unique();
            $table->string('nama_sls');
            // Adding Postgis Geometry Column (MultiPolygon, 4326/WGS84)
            $table->geometry('geom', 'multiPolygon', 4326);
            $table->enum('status_sls', ['belum_cacah', 'sedang_cacah', 'selesai', 'verified_supervisor'])->default('belum_cacah');
            $table->timestamps();
        });

        Schema::create('kbli_2025', function (Blueprint $table) {
            $table->string('kode_kbli', 5)->primary();
            $table->text('deskripsi');
            $table->char('kategori', 1);
            $table->timestamps();
        });

        Schema::create('usaha_pra_list', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->string('nomor_usaha_lama')->nullable();
            $table->string('nama_usaha');
            $table->foreignUuid('kode_bs_id')->references('id')->on('wilayah_kerja');
            // Old Coordinate points
            $table->geometry('koordinat_lama', 'point', 4326)->nullable();
            $table->enum('status_lapangan', ['aktif', 'tutup', 'pindah', 'berubah_kbli', 'belum_ditemui'])->default('belum_ditemui');
            $table->timestamps();
        });

        Schema::create('entri_sensus', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('id_usaha_pra_list')->nullable()->references('id')->on('usaha_pra_list');
            $table->foreignId('id_enumerator')->constrained('users');
            $table->foreignUuid('kode_bs_id')->references('id')->on('wilayah_kerja');
            
            $table->string('nama_usaha_final');
            $table->string('kode_kbli_final', 5);
            $table->foreign('kode_kbli_final')->references('kode_kbli')->on('kbli_2025');
            
            $table->enum('skala_usaha', ['Mikro', 'Kecil', 'Menengah', 'Besar']);
            $table->integer('jumlah_tenaga_kerja')->default(0);
            
            // Sync / CAPI fields
            $table->geometry('koordinat_baru', 'point', 4326);
            $table->timestamp('timestamp_wawancara')->nullable();
            $table->longText('qr_signature')->nullable();
            $table->boolean('is_synced')->default(false);
            $table->text('payload_terenkripsi')->nullable(); // For sensitive turnover data
            
            $table->timestamps();
        });

        Schema::create('penugasan_enumerator', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->constrained('users')->onDelete('cascade');
            $table->foreignUuid('wilayah_kerja_id')->references('id')->on('wilayah_kerja')->onDelete('cascade');
            $table->timestamps();
        });
    }

    /**
     * Reverse the migrations.
     */
    public function down(): void
    {
        Schema::dropIfExists('penugasan_enumerator');
        Schema::dropIfExists('entri_sensus');
        Schema::dropIfExists('usaha_pra_list');
        Schema::dropIfExists('kbli_2025');
        Schema::dropIfExists('wilayah_kerja');
    }
};
