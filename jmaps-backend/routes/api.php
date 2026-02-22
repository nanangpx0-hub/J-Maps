<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Api\CapiSyncController;

/*
|--------------------------------------------------------------------------
| API Routes
|--------------------------------------------------------------------------
|
| Rute-rute di bawah ini mengendalikan pertukaran data antara
| Aplikasi Mobile/PWA Pencacah Sensus dengan Database tersentral (SE2026).
| Pada Fase Production, rute-rute ini dilindungi middleware `auth:sanctum`.
|
*/

// Endpoint sinkronisasi data CAPI luring (SQLite) ke server utama (PostgreSQL)
Route::post('/sync-sensus', [CapiSyncController::class, 'syncSensus']);

// Endpoint mengunduh file Pre-list untuk disimpan ke SQLite HP
// Route::get('/download-prelist/{kode_bs}', [CapiSyncController::class, 'downloadPrelist']);

// Endpoint mengunduh referensi KBLI 2025 terbaru
// Route::get('/referensi/kbli2025', [CapiSyncController::class, 'getKbli']);

// Endpoint otentikasi awal Enumerator
// Route::post('/login-enumerator', [AuthController::class, 'loginMobile']);
