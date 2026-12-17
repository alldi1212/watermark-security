# Uji penerimaan manual

1. Setup Super Admin pertama melalui `python -m modules.setup_admin`, lalu pastikan setup kedua ditolak.
2. Daftarkan User, login, logout, dan ubah password. Pastikan password lama gagal setelah perubahan.
3. Buat Admin dari akun Super Admin. Pastikan User dan Admin tidak dapat membuat Admin.
4. Coba navigasi langsung ke halaman admin sebagai User; backend harus menolak operasi administratif.
5. Nonaktifkan akun User dan pastikan sesi/login akun itu tidak dapat mengakses aplikasi.
6. Unggah JPG/PNG valid, file palsu ber-ekstensi gambar, gambar terlalu besar, dan nama file dengan `../`.
7. Buat watermark teks untuk setiap posisi, warna, opacity, rotasi, dan mode tiled. Bandingkan preview dengan hasil download.
8. Buat watermark logo PNG transparan dan gabungan teks+logo, lalu periksa hasil download.
9. Login dengan dua User. Pastikan masing-masing hanya melihat riwayat dan download miliknya.
10. Ubah status, role, hapus konten, ubah pengaturan, dan backup. Pastikan aktivitas terkait muncul pada audit log.
11. Coba Admin mengubah/menghapus Super Admin; server harus menolak. Coba hapus/demote Super Admin terakhir langsung di SQLite; trigger harus menolak.
12. Buat backup, buka salinan database dengan SQLite, periksa tabel/foreign key, lalu ikuti prosedur restore offline setelah membuat salinan database aktif.
