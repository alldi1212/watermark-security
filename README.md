# Watermark Security System

Aplikasi lokal Streamlit untuk membuat watermark teks/logo, menyimpan riwayat, dan mengelola akun dengan role User, Admin, serta Super Admin.

## Fitur

- Registrasi User, login/logout, hashing Argon2, pembatasan login gagal, dan perubahan password.
- Pemeriksaan role/status di backend untuk halaman dan tindakan sensitif.
- Watermark teks, logo PNG transparan, gabungan, opacity, ukuran, rotasi, posisi, tiled, preview, dan download.
- Validasi konten file, batas ukuran/resolusi, nama output acak, dan hash SHA-256.
- Riwayat pribadi dengan pemeriksaan kepemilikan, dashboard per role, manajemen user, audit log, konfigurasi, dan backup SQLite.
- Pengiriman laporan User dan antrean laporan untuk Admin/Super Admin.
- Restore backup tervalidasi oleh Super Admin, dengan backup pengaman sebelum database diganti.
- Setup Super Admin pertama dengan prompt interaktif, tanpa kredensial default di source.

## Instalasi (Python 3.11+)

```powershell
cd WatermarkSecurity
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Buat Super Admin pertama

Jalankan sekali. Pilih password unik dan simpan dengan aman.

```powershell
python -m modules.setup_admin
```

Database dan tabel SQLite dibuat saat setup atau saat aplikasi berjalan pertama kali. Tidak ada Super Admin/password default. Akun Admin berikutnya dibuat dari halaman Super Admin.

## Reset password akun yang sudah ada

Jika password Admin atau Super Admin terlupa, jalankan dari folder proyek. Perintah ini hanya tersedia di konsol lokal, meminta konfirmasi `RESET`, dan mencatat tindakan ke audit log. Database serta riwayat tidak dihapus.

```powershell
.\.venv\Scripts\python.exe -m modules.reset_password
```

## Jalankan aplikasi

```powershell
streamlit run app.py
```

## Struktur

```text
WatermarkSecurity/
├── app.py, requirements.txt, README.md
├── config/settings.py
├── database/db.py, schema.sql
├── modules/auth.py, permissions.py, watermark.py, security.py, history.py, audit.py, backup.py
├── pages/ (dashboard, generator, riwayat, admin, superadmin, settings)
├── assets/fonts/
├── uploads/
├── outputs/
├── backups/
└── tests/
```

## Keamanan dan pengoperasian

- Password Argon2, role/status dibaca ulang dari SQLite, registrasi publik hanya membuat role User, dan tindakan administratif dicatat.
- Admin tidak dapat mengubah role/status atau menghapus Super Admin. Trigger database melindungi Super Admin terakhir.
- User hanya membaca riwayat/file miliknya. File diunduh setelah pemeriksaan kepemilikan.
- Gambar divalidasi berdasarkan konten, format, ukuran, dan resolusi. Nama file unggahan tidak dipakai untuk membuat path output.
- IP tidak direkam karena Streamlit tidak menyediakan IP klien tepercaya secara default.
- Untuk deploy ke jaringan publik, siapkan HTTPS, pengelolaan secret/proxy yang sesuai, backup terenkripsi, dan kebijakan retensi. Konfigurasi ini ditujukan untuk pemakaian lokal.
- Restore melalui menu Super Admin memerlukan konfirmasi dan membuat backup pengaman sebelum mengganti database aktif.

## Verifikasi

```powershell
python -m unittest discover -s tests -v
```

Kasus otomatis mencakup hashing password, validasi gambar, pemisahan data riwayat, batas role, generator teks/logo, setup akun, laporan, serta backup/restore. Skenario UI manual ada di `tests/TEST_PLAN.md`.
