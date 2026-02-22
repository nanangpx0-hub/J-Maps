<?php

namespace Database\Seeders;

use Illuminate\Database\Console\Seeds\WithoutModelEvents;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;

class Kbli2025Seeder extends Seeder
{
    /**
     * Run the database seeds.
     */
    public function run(): void
    {
        $data_mentah = [
            ['kode_kbli' => '01111', 'deskripsi' => 'Pertanian Padi Hibrida', 'kategori' => 'A'],
            ['kode_kbli' => '01112', 'deskripsi' => 'Pertanian Padi Inbrida', 'kategori' => 'A'],
            ['kode_kbli' => '47111', 'deskripsi' => 'Perdagangan Eceran Berbagai Macam Barang Yang Utamanya Pelengkap Kebutuhan Pangan, Minuman Atau Tembakau Di Minimarket/Supermarket/Hypermarket', 'kategori' => 'G'],
            ['kode_kbli' => '47211', 'deskripsi' => 'Perdagangan Eceran Padi dan Palawija di Toko', 'kategori' => 'G'],
            ['kode_kbli' => '56101', 'deskripsi' => 'Restoran dan Penyediaan Makanan Keliling', 'kategori' => 'I'],
            ['kode_kbli' => '56102', 'deskripsi' => 'Warung Makan', 'kategori' => 'I'],
            ['kode_kbli' => '56303', 'deskripsi' => 'Rumah Minum/Kafe', 'kategori' => 'I'],
            ['kode_kbli' => '62012', 'deskripsi' => 'Aktivitas Pengembangan Aplikasi Perdagangan Melalui Internet (E-Commerce)', 'kategori' => 'J'],
            ['kode_kbli' => '62019', 'deskripsi' => 'Aktivitas Pemrograman Komputer Lainnya', 'kategori' => 'J'],
            ['kode_kbli' => '96200', 'deskripsi' => 'Aktivitas Pencucian dan Pembersihan Tekstil dan Produk Tekstil (Laundry)', 'kategori' => 'S']
        ];

        // Mass insert untuk kamus KBLI
        DB::table('kbli_2025')->insert($data_mentah);
    }
}
