import fitz  # PyMuPDF untuk membaca PDF
import cv2
import numpy as np
import pytesseract
import re
from PIL import Image
import os
import customtkinter as ctk
from tkinter import filedialog, messagebox
import openpyxl 
from datetime import datetime 
import concurrent.futures
import threading
import json
import time
import uuid
import shutil

# --- KONFIGURASI TESSERACT ---
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# --- KONFIGURASI TEMA TAMPILAN ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ==========================================
# --- FUNGSI WORKER BATCH EKSTRAKSI ---
# ==========================================
def apakah_halaman_kosong(img_array):
    img_gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    return np.std(img_gray) < 15

def perjelas_gambar(img_array):
    img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    kernel = np.array([[0, -1, 0], [-1, 5,-1], [0, -1, 0]])
    return cv2.cvtColor(cv2.filter2D(img_cv, -1, kernel), cv2.COLOR_BGR2RGB)

def cari_kode_peta(img_array):
    teks = pytesseract.image_to_string(cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY))
    pencarian = re.search(r'\b3509\d{12}\b', teks)
    return pencarian.group(0) if pencarian else None

def worker_ekstraksi(file_path, folder_output):
    """
    Fungsi worker independen untuk memproses 1 file secara penuh (via multiprocessing).
    Menghasilkan file .jpg DENGAN NAMA TEMPORER (UUID). Main thread yang akan melakukan
    resolve conflict dan renaming final.
    """
    hasil = {
        'file': file_path,
        'nama_file': os.path.basename(file_path),
        'status': 'gagal',
        'hal_sukses': 0,
        'hal_dilewati': 0,
        'pesan': '',
        'temp_files': [] # List of tuple (temp_path, target_final_name)
    }
    
    try:
        ekstensi = os.path.splitext(file_path)[1].lower()
        nama_asli_tanpa_ext = os.path.splitext(hasil['nama_file'])[0]
        
        if ekstensi == '.pdf':
            doc = fitz.open(file_path)
            jml_hal = len(doc)
            
            for i in range(jml_hal):
                pix = doc.load_page(i).get_pixmap(matrix=fitz.Matrix(3.0, 3.0))
                img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                
                if apakah_halaman_kosong(img_array):
                    hasil['hal_dilewati'] += 1
                else:
                    img_diperjelas = perjelas_gambar(img_array)
                    kode = cari_kode_peta(img_array)
                    
                    nama_baru = kode if kode else f"{nama_asli_tanpa_ext}_Hal_{i+1}"
                    target_final_name = f"{nama_baru}.jpg"
                    
                    # Simpan dengan nama temporer UUID
                    temp_name = f"temp_{uuid.uuid4().hex}.jpg"
                    jalur_simpan_temp = os.path.join(folder_output, temp_name)
                    
                    Image.fromarray(img_diperjelas).save(jalur_simpan_temp, "JPEG", quality=95)
                    
                    hasil['temp_files'].append((jalur_simpan_temp, target_final_name))
                    hasil['hal_sukses'] += 1
            
            doc.close()
            hasil['status'] = 'sukses'
            hasil['pesan'] = f"Selesai (Sukses {hasil['hal_sukses']} hal, Lewat {hasil['hal_dilewati']} hal kosong)"
            
        elif ekstensi in ['.jpg', '.jpeg', '.png', '.tif', '.tiff']:
            img = Image.open(file_path).convert('RGB')
            img_array = np.array(img)
            
            img_diperjelas = perjelas_gambar(img_array)
            kode = cari_kode_peta(img_array)
            
            nama_baru = kode if kode else nama_asli_tanpa_ext
            target_final_name = f"{nama_baru}.jpg"
            
            temp_name = f"temp_{uuid.uuid4().hex}.jpg"
            jalur_simpan_temp = os.path.join(folder_output, temp_name)
            
            Image.fromarray(img_diperjelas).save(jalur_simpan_temp, "JPEG", quality=95)
            
            hasil['temp_files'].append((jalur_simpan_temp, target_final_name))
            hasil['hal_sukses'] = 1
            hasil['status'] = 'sukses'
            hasil['pesan'] = "Selesai (Gambar dikonversi)"
            
        else:
            hasil['status'] = 'dilewati'
            hasil['pesan'] = "Format tidak didukung"
            
    except Exception as e:
        hasil['status'] = 'gagal'
        hasil['pesan'] = f"Error: {str(e)}"
        
    return hasil

# ==========================================
# --- FUNGSI UTILITAS BERSAMA ---
# ==========================================
def get_sequential_name(base_folder, original_name):
    """
    Dibersihkan dari \\_XX jika ada, kemudian dicari nomor suffix _X terkecil
    yang belum ada di dir tsb.
    """
    nama, ext = os.path.splitext(original_name)
    # Cek apakah nama belakangnya sudah '_angka' (Cegah nama file _1_1_1)
    match = re.search(r'_(\d+)$', nama)
    if match:
        nama = nama[:match.start()]
    
    counter = 1
    while True:
        new_name = f"{nama}_{counter}{ext}"
        if not os.path.exists(os.path.join(base_folder, new_name)):
            return new_name
        counter += 1

def atomic_replace(src, dst):
    """Memindahkan src ke dst dengan overwrite paksa yang amanOS"""
    try:
        os.replace(src, dst)
    except OSError:
        # Fallback misal beda partisi
        shutil.move(src, dst)

# ==========================================
# --- MANAJEMEN DEVELOPER BPS ---
# ==========================================
def inisialisasi_dan_tambah_developer():
    file_dev = "developer_bps_db.json"
    db_dev = []
    
    if os.path.exists(file_dev):
        try:
            with open(file_dev, 'r') as f:
                db_dev = json.load(f)
        except Exception:
            db_dev = []
            
    def is_email_valid(email):
        # Regex standard untuk validasi email
        pola = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        return re.match(pola, email) is not None

    def cari_email_duplikat(email_target):
        for d in db_dev:
            if d.get('email', '').strip().lower() == email_target.strip().lower():
                return True
        return False

    def simpan_developer(nama, email, instansi, role="developer"):
        if not is_email_valid(email):
            print(f"Sistem: Gagal menambah '{nama}'. Format email tidak valid: {email}")
            return False
            
        if cari_email_duplikat(email):
            print(f"Sistem: Gagal menambah '{nama}'. Email {email} sudah terdaftar di sistem.")
            return False
            
        developer_baru = {
            "nama": nama,
            "email": email,
            "instansi": instansi,
            "role": role,
            "ditambahkan_pada": str(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        }
        db_dev.append(developer_baru)
        
        try:
            with open(file_dev, 'w') as f:
                json.dump(db_dev, f, indent=4)
            print(f"Sistem: Developer '{nama}' berhasil ditambahkan ke database.")
            return True
        except Exception:
            return False

    # Mendaftarkan Nanang Pamungkas (berjalan atomic sekali)
    simpan_developer(
        "Nanang Pamungkas", 
        "nanang.pamungkas@bps.go.id", 
        "BPS Kabupaten Jember"
    )

def ambil_semua_developer():
    file_dev = "developer_bps_db.json"
    if os.path.exists(file_dev):
        try:
            with open(file_dev, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return []

# ==========================================
# --- GUI DIALOG KONFLIK ---
# ==========================================
class DialogKonflik(ctk.CTkToplevel):
    def __init__(self, master, file_name, folder_path, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.geometry("450x260")
        self.title("Peringatan: Konflik Nama File")
        self.resizable(False, False)
        # Bikin modal (fokus terkunci)
        self.transient(master)
        self.grab_set()

        self.keputusan = None
        self.file_name = file_name
        self.folder_path = folder_path
        
        self.suggested_name = get_sequential_name(self.folder_path, self.file_name)

        lbl = ctk.CTkLabel(self, text="⚠️ File dengan nama ini sudah ada:", font=ctk.CTkFont(weight="bold", size=14))
        lbl.pack(pady=(20, 5))
        
        lbl_file = ctk.CTkLabel(self, text=file_name, text_color="#ffcc00", font=ctk.CTkFont(weight="bold"))
        lbl_file.pack()

        self.pilihan = ctk.StringVar(value="rename")
        
        frame_radio = ctk.CTkFrame(self, fg_color="transparent")
        frame_radio.pack(pady=15)

        r1 = ctk.CTkRadioButton(frame_radio, text="Simpan Baru (Rename Otomatis)", variable=self.pilihan, value="rename", command=self.update_preview)
        r1.grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        r2 = ctk.CTkRadioButton(frame_radio, text="Timpa File Lama (Replace)", variable=self.pilihan, value="replace", command=self.update_preview)
        r2.grid(row=1, column=0, padx=10, pady=5, sticky="w")
        
        r3 = ctk.CTkRadioButton(frame_radio, text="Lewati / Batal (Skip)", variable=self.pilihan, value="skip", command=self.update_preview)
        r3.grid(row=2, column=0, padx=10, pady=5, sticky="w")

        self.lbl_preview = ctk.CTkLabel(self, text=f"Hasil: {self.suggested_name}", text_color="#00ff00", font=ctk.CTkFont(size=12))
        self.lbl_preview.pack(pady=5)

        btn_ok = ctk.CTkButton(self, text="Konfirmasi", command=self.on_ok)
        btn_ok.pack(pady=10)

        # Mencegah penutupan x window tanpa return nilai
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def update_preview(self):
        val = self.pilihan.get()
        if val == "rename":
            self.lbl_preview.configure(text=f"Hasil: {self.suggested_name}", text_color="#00ff00")
        elif val == "replace":
            self.lbl_preview.configure(text=f"Awas! Data di {self.file_name} akan hilang/ditimpa", text_color="#ff5555")
        else:
            self.lbl_preview.configure(text="File ini akan diabaikan", text_color="gray")

    def on_ok(self):
        self.keputusan = {
            "aksi": self.pilihan.get(),
            "new_name": self.suggested_name if self.pilihan.get() == "rename" else self.file_name
        }
        self.grab_release()
        self.destroy()
        
    def on_close(self):
        self.keputusan = {"aksi": "skip", "new_name": self.file_name}
        self.grab_release()
        self.destroy()

# ==========================================
# --- CLASS UTAMA GUI ---
# ==========================================
class AplikasiPemotongPeta(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("J-MAPS - Ekstraksi & Konversi Peta") 
        self.geometry("750x700") 
        self.resizable(False, False)
        
        # Variabel State Batch Ekstraksi
        self.mode_input_ekstraksi = ctk.StringVar(value="Folder") # Default ke Folder Mode
        self.path_input_ekstraksi = ""
        self.folder_output_ekstraksi = ""
        self.is_extracting = False
        self.cancel_event = threading.Event()
        self.state_file_path = ""
        
        # Variabel Sinkronisasi Dialog Antar Thread
        self.antrian_konflik = [] 
        self.event_konflik = threading.Event()
        self.hasil_konflik_terkini = None
        
        # Variabel Tab Konversi
        self.file_input_konversi = "" 
        self.folder_output_konversi = ""
        
        # --- BAGIAN JUDUL UTAMA ---
        self.label_judul = ctk.CTkLabel(self, text="🗺️ J-MAPS", font=ctk.CTkFont(size=28, weight="bold"))
        self.label_judul.pack(pady=(20, 0))
        
        self.label_sub = ctk.CTkLabel(self, text="Pemisah, Peningkat Kualitas, & Konverter Peta", text_color="gray")
        self.label_sub.pack(pady=(0, 15))

        # --- MEMBUAT TABVIEW ---
        self.tabview = ctk.CTkTabview(self, width=700, height=550, corner_radius=15)
        self.tabview.pack(padx=20, pady=5, fill="both", expand=True)
        
        self.tab_1 = self.tabview.add("🔍 Ekstraksi Peta Batch")
        self.tab_2 = self.tabview.add("🔄 Konversi File")
        self.tab_info = self.tabview.add("ℹ️ Tentang & Tim")

        self.setup_tab_ekstraksi()
        self.setup_tab_konversi()
        self.setup_tab_info()
        
        # Jalankan loop pemeriksa untuk dialog sinkron
        self.cek_pesan_konflik()

    def catat_log(self, aktivitas, status, pesan):
        file_log = "Log_Aktivitas_JMAPS.xlsx"
        waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            if not os.path.exists(file_log):
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Log Aktivitas"
                ws.append(["Waktu", "Aktivitas", "Status", "Keterangan"])
            else:
                wb = openpyxl.load_workbook(file_log)
                ws = wb.active
            ws.append([waktu_sekarang, aktivitas, status, pesan])
            ws.column_dimensions['A'].width = 20
            ws.column_dimensions['B'].width = 25
            ws.column_dimensions['C'].width = 15
            ws.column_dimensions['D'].width = 80
            wb.save(file_log)
        except Exception:
            pass

    def setup_tab_ekstraksi(self):
        # Frame Mode Pilihan Input
        frame_mode_eks = ctk.CTkFrame(self.tab_1, fg_color="transparent")
        frame_mode_eks.pack(pady=5)
        self.label_mode_eks = ctk.CTkLabel(frame_mode_eks, text="Mode Pemrosesan Input:", font=ctk.CTkFont(weight="bold"))
        self.label_mode_eks.pack(side="left", padx=10)
        
        self.radio_mode_folder = ctk.CTkRadioButton(frame_mode_eks, text="Pilih Folder (Batch Banyak File)", variable=self.mode_input_ekstraksi, value="Folder", command=self.ubah_mode_input_eks)
        self.radio_mode_folder.pack(side="left", padx=10)
        self.radio_mode_file = ctk.CTkRadioButton(frame_mode_eks, text="Pilih 1 File (Single File)", variable=self.mode_input_ekstraksi, value="File", command=self.ubah_mode_input_eks)
        self.radio_mode_file.pack(side="left", padx=10)

        frame_input1 = ctk.CTkFrame(self.tab_1, fg_color="transparent")
        frame_input1.pack(pady=5, fill="x")
        self.btn_pilih_in_eks = ctk.CTkButton(frame_input1, text="📁 Pilih Folder Input", command=self.pilih_sumber_input_ekstraksi, width=150)
        self.btn_pilih_in_eks.pack(side="left", padx=20)
        self.label_in_eks = ctk.CTkLabel(frame_input1, text="Belum ada folder input (Berisi PDF/Gambar)", text_color="#a0a0a0")
        self.label_in_eks.pack(side="left", padx=10)

        frame_input2 = ctk.CTkFrame(self.tab_1, fg_color="transparent")
        frame_input2.pack(pady=5, fill="x")
        self.btn_pilih_folder_out_eks = ctk.CTkButton(frame_input2, text="📁 Pilih Folder Output", command=self.pilih_folder_output_ekstraksi, width=150)
        self.btn_pilih_folder_out_eks.pack(side="left", padx=20)
        self.label_folder_out_eks = ctk.CTkLabel(frame_input2, text="Belum ada folder output", text_color="#a0a0a0")
        self.label_folder_out_eks.pack(side="left", padx=10)

        self.check_resume = ctk.CTkCheckBox(self.tab_1, text="Lanjutkan proses terhenti (Resume dari state file)", font=ctk.CTkFont(size=12))
        self.check_resume.pack(pady=5)
        self.check_resume.select() 

        frame_btn = ctk.CTkFrame(self.tab_1, fg_color="transparent")
        frame_btn.pack(pady=10)
        self.btn_proses_eks = ctk.CTkButton(frame_btn, text="🚀 Mulai Ekstraksi Batch", font=ctk.CTkFont(weight="bold"), fg_color="#28a745", hover_color="#218838", command=self.mulai_thread_ekstraksi)
        self.btn_proses_eks.pack(side="left", padx=10)
        self.btn_batal_eks = ctk.CTkButton(frame_btn, text="🛑 Batal / Berhenti", font=ctk.CTkFont(weight="bold"), fg_color="#dc3545", hover_color="#c82333", command=self.batalkan_ekstraksi, state="disabled")
        self.btn_batal_eks.pack(side="left", padx=10)

        self.label_stats_eks = ctk.CTkLabel(self.tab_1, text="Total: 0 | Sukses: 0 | Gagal: 0 | Dilewati: 0 | ETA: --:--", font=ctk.CTkFont(size=13, weight="bold"))
        self.label_stats_eks.pack(pady=(5, 5))
        
        self.progress_bar_eks = ctk.CTkProgressBar(self.tab_1, width=600)
        self.progress_bar_eks.pack(pady=5)
        self.progress_bar_eks.set(0)
        
        self.label_progress_eks = ctk.CTkLabel(self.tab_1, text="Menunggu...", font=ctk.CTkFont(size=12))
        self.label_progress_eks.pack()
        
        self.log_textbox = ctk.CTkTextbox(self.tab_1, width=650, height=200)
        self.log_textbox.pack(pady=10)
        self.log_textbox.configure(state="disabled")

    def ubah_mode_input_eks(self):
        self.path_input_ekstraksi = ""
        mode = self.mode_input_ekstraksi.get()
        if mode == "Folder":
            self.btn_pilih_in_eks.configure(text="📁 Pilih Folder Input")
            self.label_in_eks.configure(text="Belum ada folder input (Berisi PDF/Gambar)", text_color="#a0a0a0")
            self.btn_proses_eks.configure(text="🚀 Mulai Ekstraksi Batch")
        else:
            self.btn_pilih_in_eks.configure(text="📄 Pilih File PDF/IMG")
            self.label_in_eks.configure(text="Belum ada file dipilih", text_color="#a0a0a0")
            self.btn_proses_eks.configure(text="🚀 Mulai Ekstraksi")

    def pilih_sumber_input_ekstraksi(self):
        mode = self.mode_input_ekstraksi.get()
        if mode == "Folder":
            self.path_input_ekstraksi = filedialog.askdirectory()
            if self.path_input_ekstraksi:
                nama = self.path_input_ekstraksi
                self.label_in_eks.configure(text="..."+nama[-45:] if len(nama)>45 else nama, text_color="white")
        else:
            self.path_input_ekstraksi = filedialog.askopenfilename(filetypes=[("Supported Files", "*.pdf *.jpg *.jpeg *.png *.tif *.tiff")])
            if self.path_input_ekstraksi:
                nama = os.path.basename(self.path_input_ekstraksi)
                self.label_in_eks.configure(text=nama[:45]+"..." if len(nama)>45 else nama, text_color="white")

    def pilih_folder_output_ekstraksi(self):
        self.folder_output_ekstraksi = filedialog.askdirectory()
        if self.folder_output_ekstraksi:
            nama = self.folder_output_ekstraksi
            self.label_folder_out_eks.configure(text="..."+nama[-45:] if len(nama)>45 else nama, text_color="white")

    def batalkan_ekstraksi(self):
        if self.is_extracting:
            self.tulis_log_ui("⚠️ PEMBATALAN DIPROSES. Sedang menunggu task berjalan selesai...")
            self.cancel_event.set()
            self.btn_batal_eks.configure(state="disabled")

    def tulis_log_ui(self, pesan):
        waktu = datetime.now().strftime("%H:%M:%S")
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", f"[{waktu}] {pesan}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def muat_state_ekstraksi(self):
        state = {}
        if self.check_resume.get() == 1 and os.path.exists(self.state_file_path):
            try:
                with open(self.state_file_path, 'r') as f:
                    state = json.load(f)
            except Exception:
                self.tulis_log_ui("⚠️ Gagal membaca state file.")
        return state

    def simpan_state_ekstraksi(self, state):
        try:
            with open(self.state_file_path, 'w') as f:
                json.dump(state, f, indent=4)
        except Exception:
            pass

    # ---- SISTEM IPC DIALOG KONFLIK ----
    def cek_pesan_konflik(self):
        if self.antrian_konflik:
            # Ambil item pertama
            req = self.antrian_konflik.pop(0)
            file_name_target = req['file_name']
            
            # Tampilkan modal dialog di main UI Thread
            dialog = DialogKonflik(self, file_name_target, self.folder_output_ekstraksi)
            self.wait_window(dialog)
            
            # Modal ditutup, simpan hasil dan lepas event agar thread background lanjut
            self.hasil_konflik_terkini = dialog.keputusan
            self.event_konflik.set()
            
        self.after(200, self.cek_pesan_konflik) # Cek setiap 200ms

    def tampilkan_konflik_blocking(self, target_name):
        """Dipanggil dari THREAD BACKGROUND. Meminta thread GUI untuk pop_up"""
        self.event_konflik.clear()
        self.antrian_konflik.append({'file_name': target_name})
        self.event_konflik.wait() # Blocking wait until event is set by GUI thread
        return self.hasil_konflik_terkini
    # -----------------------------------

    def mulai_thread_ekstraksi(self):
        if not self.path_input_ekstraksi or not self.folder_output_ekstraksi:
            messagebox.showwarning("Peringatan", "Pilih Input (File/Folder) dan Output terlebih dahulu!")
            return
        if self.is_extracting:
            return
            
        self.is_extracting = True
        self.cancel_event.clear()
        
        self.btn_proses_eks.configure(state="disabled")
        self.btn_batal_eks.configure(state="normal")
        self.btn_pilih_in_eks.configure(state="disabled")
        self.btn_pilih_folder_out_eks.configure(state="disabled")
        self.radio_mode_folder.configure(state="disabled")
        self.radio_mode_file.configure(state="disabled")
        self.progress_bar_eks.set(0)
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")
        self.state_file_path = os.path.join(self.folder_output_ekstraksi, "ekstraksi_state.json")
        
        thread = threading.Thread(target=self.proses_batch_ekstraksi, daemon=True)
        thread.start()

    def proses_batch_ekstraksi(self):
        try:
            self.tulis_log_ui("🔍 Menyiapkan file input...")
            semua_file = []
            format_didukung = ('.pdf', '.jpg', '.jpeg', '.png', '.tif', '.tiff')
            mode = self.mode_input_ekstraksi.get()
            
            if mode == "Folder":
                for root, dirs, files in os.walk(self.path_input_ekstraksi):
                    for f in files:
                        if f.lower().endswith(format_didukung):
                            semua_file.append(os.path.join(root, f))
            else:
                if self.path_input_ekstraksi.lower().endswith(format_didukung):
                    semua_file.append(self.path_input_ekstraksi)
            
            total_file = len(semua_file)
            if total_file == 0:
                self.tulis_log_ui("ℹ️ Tidak ada file peta didukung (PDF/IMG) di folder input.")
                self.after(0, self.selesai_batch, "Scan Batal", "Selesai", "Tidak ada file valid.")
                return

            self.tulis_log_ui(f"✅ Ditemukan {total_file} file.")
            
            state_data = self.muat_state_ekstraksi()
            file_antrian = []
            
            for path in semua_file:
                if path in state_data and state_data[path] == 'sukses':
                    pass
                else:
                    file_antrian.append(path)
            
            belum_diproses = len(file_antrian)
            sudah_diproses = total_file - belum_diproses
            
            self.tulis_log_ui(f"🚀 Memulai antrian: {belum_diproses} file (Melewati {sudah_diproses} karena Resume).")
            
            jml_sukses = sudah_diproses
            jml_gagal = 0
            jml_skip = 0
            waktu_mulai = time.time()
            
            max_workers = os.cpu_count() or 4
            self.tulis_log_ui(f"⚙️ Multiprocessing ProcessPoolExecutor berjalan dengan {max_workers} worker...")
            
            with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(worker_ekstraksi, p, self.folder_output_ekstraksi): p for p in file_antrian}
                
                selesai_sesi_ini = 0
                for future in concurrent.futures.as_completed(futures):
                    if self.cancel_event.is_set():
                        self.tulis_log_ui("🛑 Interupsi terbaca, menghentikan sisa task...")
                        break
                        
                    try:
                        hasil = future.result()
                        nama = hasil['nama_file']
                        path_asli = hasil['file']
                        
                        if hasil['status'] == 'sukses':
                            # --- RESOLUSI KONFLIK DISINI (di Background Thread, IPC ke GUI) ---
                            file_skip_di_sebuah_page = False
                            for temp_path, target_name in hasil['temp_files']:
                                full_target = os.path.join(self.folder_output_ekstraksi, target_name)
                                final_write_path = full_target
                                custom_terjadi = ""
                                
                                if os.path.exists(full_target):
                                    # Konflik! Munculkan dialog blocking
                                    keputusan = self.tampilkan_konflik_blocking(target_name)
                                    aksi = keputusan['aksi']
                                    
                                    if aksi == 'skip':
                                        os.remove(temp_path) # bersih temp
                                        file_skip_di_sebuah_page = True
                                        custom_terjadi = "(Di-skip user)"
                                        continue # lanjut ke image dr pdf berikutnya klo ada
                                    elif aksi == 'rename':
                                        final_write_path = os.path.join(self.folder_output_ekstraksi, keputusan['new_name'])
                                        custom_terjadi = f"(Ganti Nama {keputusan['new_name']})"
                                    elif aksi == 'replace':
                                        custom_terjadi = "(Ditimpakan)"
                                        pass # Replace, tetep pakai full_target

                                # Lakukan rename temp file menjadi final target dengan flag replace amanOS
                                atomic_replace(temp_path, final_write_path)
                                if custom_terjadi:
                                    self.tulis_log_ui(f"⚠️ Konflik pd {target_name} {custom_terjadi}")

                            if not file_skip_di_sebuah_page:
                                jml_sukses += 1
                                state_data[path_asli] = 'sukses'
                                self.tulis_log_ui(f"✅ [SUKSES] {nama} - {hasil['pesan']}")
                            else:
                                jml_skip += 1
                                state_data[path_asli] = 'dilewati'
                                self.tulis_log_ui(f"⏭️ [LEWAT] {nama} - Dilewati karena opsi konflik.")
                                
                        elif hasil['status'] == 'dilewati':
                            jml_skip += 1
                            state_data[path_asli] = 'dilewati'
                            self.tulis_log_ui(f"⏭️ [LEWAT] {nama} - {hasil['pesan']}")
                        else:
                            jml_gagal += 1
                            state_data[path_asli] = 'gagal'
                            self.tulis_log_ui(f"❌ [GAGAL] {nama} - {hasil['pesan']}")
                            
                    except Exception as exc:
                        try:
                            kunci_file = list(futures.keys())[list(futures.values()).index(future)] if future in futures.values() else "Unknown"
                        except Exception:
                            kunci_file = "Unknown"
                        jml_gagal += 1
                        state_data[kunci_file] = 'gagal'
                        self.tulis_log_ui(f"❌ [FATAL] Task Crash pada {os.path.basename(str(kunci_file))}: {exc}")
                        
                    selesai_sesi_ini += 1
                    progres_keseluruhan = sudah_diproses + selesai_sesi_ini
                    
                    waktu_berjalan = time.time() - waktu_mulai
                    if selesai_sesi_ini > 0:
                        kecepatan = waktu_berjalan / selesai_sesi_ini
                        eta_detik = kecepatan * (belum_diproses - selesai_sesi_ini)
                        menit, detik = divmod(int(eta_detik), 60)
                        eta_str = f"{menit:02d}:{detik:02d}"
                    else:
                        eta_str = "--:--"
                    
                    self.after(0, self.update_ui_progress, progres_keseluruhan, total_file, jml_sukses, jml_gagal, jml_skip, eta_str)
                    
                    if selesai_sesi_ini % 10 == 0:
                        self.simpan_state_ekstraksi(state_data)

            self.simpan_state_ekstraksi(state_data)
            
            if self.cancel_event.is_set():
                st = "Dibatalkan"
                ps = f"Proses dihentikan. Selesai: {jml_sukses}/{total_file}."
            else:
                st = "Selesai"
                ps = f"Batch selesai. Sukses: {jml_sukses}, Gagal: {jml_gagal} dari {total_file}."
                
            self.tulis_log_ui(f"🏁 {ps}")
            self.after(0, self.selesai_batch, "Ekstraksi Batch", st, ps)
            
        except Exception as e:
            self.tulis_log_ui(f"⚠️ Terjadi error di loop ekstraksi: {e}")
            self.after(0, self.selesai_batch, "Ekstraksi Crash", "Error", str(e))

    def update_ui_progress(self, current, total, sukses, gagal, skip, eta):
        self.progress_bar_eks.set(current / total if total > 0 else 0)
        self.label_stats_eks.configure(text=f"Total: {total} | Sukses: {sukses} | Gagal: {gagal} | Lewati: {skip} | ETA: {eta}")
        self.label_progress_eks.configure(text=f"Mengekstrak file {current} dari {total}...")

    def selesai_batch(self, aktivitas, st, ps):
        self.catat_log(aktivitas, st, ps)
        self.is_extracting = False
        self.btn_proses_eks.configure(state="normal")
        self.btn_batal_eks.configure(state="disabled", text="🛑 Batal / Berhenti")
        self.btn_pilih_in_eks.configure(state="normal")
        self.btn_pilih_folder_out_eks.configure(state="normal")
        self.radio_mode_folder.configure(state="normal")
        self.radio_mode_file.configure(state="normal")
        self.label_progress_eks.configure(text=st)
        
        if st == "Dibatalkan":
            messagebox.showwarning("Dibatalkan", ps)
        elif st == "Selesai":
            messagebox.showinfo("Selesai", ps)
        else:
            messagebox.showerror("Kesalahan", ps)

    def setup_tab_konversi(self):
        frame_mode = ctk.CTkFrame(self.tab_2, fg_color="transparent")
        frame_mode.pack(pady=15)
        self.label_mode = ctk.CTkLabel(frame_mode, text="Pilih Mode Konversi:")
        self.label_mode.pack(side="left", padx=10)
        self.combo_mode = ctk.CTkComboBox(frame_mode, values=["Gambar (JPG/PNG) ➡️ PDF", "PDF ➡️ Gambar (JPG)"], command=self.reset_label_konversi, width=220)
        self.combo_mode.pack(side="left")

        frame_input1 = ctk.CTkFrame(self.tab_2, fg_color="transparent")
        frame_input1.pack(pady=15, fill="x")
        self.btn_pilih_file_konv = ctk.CTkButton(frame_input1, text="📄 Pilih File Input", command=self.pilih_file_konversi, width=130)
        self.btn_pilih_file_konv.pack(side="left", padx=20)
        self.label_file_konv = ctk.CTkLabel(frame_input1, text="Belum ada file dipilih", text_color="#a0a0a0")
        self.label_file_konv.pack(side="left", padx=10)

        frame_input2 = ctk.CTkFrame(self.tab_2, fg_color="transparent")
        frame_input2.pack(pady=5, fill="x")
        self.btn_pilih_folder_konv = ctk.CTkButton(frame_input2, text="📁 Pilih Folder Output", command=self.pilih_folder_konversi, width=130)
        self.btn_pilih_folder_konv.pack(side="left", padx=20)
        self.label_folder_konv = ctk.CTkLabel(frame_input2, text="Belum ada folder", text_color="#a0a0a0")
        self.label_folder_konv.pack(side="left", padx=10)

        self.btn_proses_konv = ctk.CTkButton(self.tab_2, text="🔄 Mulai Konversi", font=ctk.CTkFont(weight="bold"), fg_color="#007bff", hover_color="#0056b3", command=self.proses_konversi)
        self.btn_proses_konv.pack(pady=30)
        
        self.label_progress_konv = ctk.CTkLabel(self.tab_2, text="Menunggu perintah...", font=ctk.CTkFont(size=12))
        self.label_progress_konv.pack()
        self.progress_bar_konv = ctk.CTkProgressBar(self.tab_2, width=400)
        self.progress_bar_konv.pack(pady=5)
        self.progress_bar_konv.set(0)

    def reset_label_konversi(self, choice):
        self.file_input_konversi = ""
        self.label_file_konv.configure(text="Belum ada file dipilih", text_color="#a0a0a0")

    def pilih_file_konversi(self):
        mode = self.combo_mode.get()
        if mode == "Gambar (JPG/PNG) ➡️ PDF":
            self.file_input_konversi = filedialog.askopenfilenames(filetypes=[("Image Files", "*.jpg *.jpeg *.png")])
            if self.file_input_konversi:
                self.label_file_konv.configure(text=f"{len(self.file_input_konversi)} file gambar dipilih", text_color="white")
        else:
            self.file_input_konversi = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
            if self.file_input_konversi:
                nama = os.path.basename(self.file_input_konversi)
                self.label_file_konv.configure(text=nama[:35]+"..." if len(nama)>35 else nama, text_color="white")

    def pilih_folder_konversi(self):
        self.folder_output_konversi = filedialog.askdirectory()
        if self.folder_output_konversi:
            nama = self.folder_output_konversi
            self.label_folder_konv.configure(text="..."+nama[-35:] if len(nama)>35 else nama, text_color="white")

    def proses_konversi(self):
        if not self.file_input_konversi or not self.folder_output_konversi:
            messagebox.showwarning("Peringatan", "Pilih file/folder di Tab Konversi!")
            return
            
        mode = self.combo_mode.get()
        self.btn_proses_konv.configure(state="disabled")
        
        try:
            if mode == "Gambar (JPG/PNG) ➡️ PDF":
                self.label_progress_konv.configure(text="Menyiapkan gambar ke PDF...")
                self.update_idletasks()
                
                skipped = 0
                for i, path_gambar in enumerate(self.file_input_konversi):
                    img = Image.open(path_gambar).convert('RGB')
                    nama_file_asli = os.path.splitext(os.path.basename(path_gambar))[0]
                    target_name = f"{nama_file_asli}.pdf"
                    
                    full_target = os.path.join(self.folder_output_konversi, target_name)
                    final_write_path = full_target
                    
                    if os.path.exists(full_target):
                        # Panggil dialog konflik di thread ui juga krn ini emang thread ui
                        d = DialogKonflik(self, target_name, self.folder_output_konversi)
                        self.wait_window(d)
                        keputusan = d.keputusan
                        
                        if keputusan['aksi'] == 'skip':
                            skipped += 1
                            continue
                        elif keputusan['aksi'] == 'rename':
                            final_write_path = os.path.join(self.folder_output_konversi, keputusan['new_name'])
                            
                    img.save(final_write_path)
                    self.progress_bar_konv.set((i + 1) / len(self.file_input_konversi))
                    self.update_idletasks()
                    
                ttl = len(self.file_input_konversi) - skipped
                pesan_sukses = f"Berhasil mengonversi {ttl} PDF terpisah ({skipped} di-skip)."
                self.catat_log("Konversi IMG ke PDF", "Sukses", pesan_sukses)
                self.label_progress_konv.configure(text="Selesai!")
                messagebox.showinfo("Sukses", pesan_sukses)

            else:
                doc = fitz.open(self.file_input_konversi)
                jml_hal = len(doc)
                skipped = 0
                for i in range(jml_hal):
                    self.label_progress_konv.configure(text=f"Mengonversi halaman {i+1} dari {jml_hal}...")
                    self.update_idletasks()
                    
                    pix = doc.load_page(i).get_pixmap(matrix=fitz.Matrix(2.0, 2.0)) 
                    target_name = f"Halaman_{i+1}.jpg"
                    full_target = os.path.join(self.folder_output_konversi, target_name)
                    final_write_path = full_target
                    
                    if os.path.exists(full_target):
                        d = DialogKonflik(self, target_name, self.folder_output_konversi)
                        self.wait_window(d)
                        keputusan = d.keputusan
                        if keputusan['aksi'] == 'skip':
                            skipped += 1
                            continue
                        elif keputusan['aksi'] == 'rename':
                            final_write_path = os.path.join(self.folder_output_konversi, keputusan['new_name'])
                            
                    pix.save(final_write_path)
                    self.progress_bar_konv.set((i + 1) / jml_hal)
                    
                ttl = jml_hal - skipped
                pesan_sukses = f"File dipecah jadi {ttl} gambar ({skipped} di-skip)."
                self.catat_log("Konversi PDF ke IMG", "Sukses", pesan_sukses)
                self.label_progress_konv.configure(text="Selesai!")
                messagebox.showinfo("Sukses", pesan_sukses)

        except Exception as e:
            self.catat_log(f"Konversi ({mode})", "Error", str(e))
            messagebox.showerror("Error", str(e))
        finally:
            self.btn_proses_konv.configure(state="normal")

    def setup_tab_info(self):
        lbl_head = ctk.CTkLabel(self.tab_info, text="Informasi Sistem J-MAPS", font=ctk.CTkFont(size=20, weight="bold"))
        lbl_head.pack(pady=(20, 10))
        
        deskripsi = ("Aplikasi J-MAPS adalah utilitas berbasis kecerdasan AI (Tesseract) "
                     "dan Multiprocessing untuk memudahkan pegawai BPS dalam memanajemen "
                     "dan memilah file Peta Digital Wilayah dalam jumlah masif.")
        lbl_desc = ctk.CTkLabel(self.tab_info, text=deskripsi, wraplength=600, justify="center")
        lbl_desc.pack(pady=5)
        
        frame_dev = ctk.CTkFrame(self.tab_info)
        frame_dev.pack(pady=20, padx=20, fill="both", expand=True)
        
        lbl_titas = ctk.CTkLabel(frame_dev, text="👨‍💻 Profil Developer & Otorisasi", font=ctk.CTkFont(weight="bold", size=14))
        lbl_titas.pack(pady=(10, 5))
        
        # Menampilkan data dari database JSON
        list_devs = ambil_semua_developer()
        
        if not list_devs:
            lbl_kosong = ctk.CTkLabel(frame_dev, text="Belum ada data developer.")
            lbl_kosong.pack(pady=20)
        else:
            for dev in list_devs:
                card = ctk.CTkFrame(frame_dev, fg_color="#2b2b2b", corner_radius=10)
                card.pack(pady=5, padx=20, fill="x")
                
                txt_nama = f"Nama: {dev.get('nama', '-')}"
                lbl_nm = ctk.CTkLabel(card, text=txt_nama, font=ctk.CTkFont(weight="bold"))
                lbl_nm.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 0))
                
                txt_role = f"Role: {str(dev.get('role', '')).upper()}"
                lbl_rl = ctk.CTkLabel(card, text=txt_role, text_color="#00aaff", font=ctk.CTkFont(size=11, weight="bold"))
                lbl_rl.grid(row=0, column=1, sticky="e", padx=15, pady=(10, 0))
                card.grid_columnconfigure(1, weight=1)
                
                txt_inst = f"Instansi: {dev.get('instansi', '-')}"
                lbl_in = ctk.CTkLabel(card, text=txt_inst, font=ctk.CTkFont(size=12))
                lbl_in.grid(row=1, column=0, columnspan=2, sticky="w", padx=15)
                
                txt_email = f"Email: {dev.get('email', '-')}"
                lbl_em = ctk.CTkLabel(card, text=txt_email, font=ctk.CTkFont(size=12))
                lbl_em.grid(row=2, column=0, columnspan=2, sticky="w", padx=15, pady=(0, 10))

if __name__ == "__main__":
    inisialisasi_dan_tambah_developer()
    app = AplikasiPemotongPeta()
    app.mainloop()