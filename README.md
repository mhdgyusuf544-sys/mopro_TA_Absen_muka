# Smart Face Attendance System

Aplikasi lokal absensi otomatis berbasis Flask, MySQL, OpenCV YuNet dan OpenCV SFace. Frontend memakai Bootstrap 5, kamera browser, serta Chart.js. Semua tombol pada halaman admin terhubung ke endpoint Flask. Absensi tidak memerlukan tombol check-in: sesudah wajah cocok dan lulus gerakan kepala sederhana, server langsung mencatat satu check-in harian.

## Jalankan Aplikasi dengan Cepat

Langkah berikut untuk menjalankan aplikasi setelah instalasi dan konfigurasi awal selesai:

1. Buka **Laragon**, lalu klik **Start All** untuk menjalankan MySQL. Jika Laragon tidak dipakai, pastikan layanan MySQL/MariaDB sudah aktif dan port database sesuai dengan `.env`.
2. Buka PowerShell di folder proyek `absen_muka`.
3. Aktifkan virtual environment Python:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Jika PowerShell menolak script aktivasi, jalankan `Set-ExecutionPolicy -Scope Process Bypass`, lalu ulangi perintah aktivasi.
4. Pastikan konfigurasi database dan akun admin sudah diisi di file `.env`.
5. Buat database/tabel dari root proyek (cukup dilakukan saat setup awal atau setelah database baru):

   ```powershell
   Get-Content .\schema.sql | mysql -u root -p
   ```

   Jika memakai Laragon dan akun database bernama selain `root`, gunakan username dari `.env` dan jalankan dengan perintah MySQL yang sesuai.
6. Buat atau perbarui akun admin dari konfigurasi `.env`:

   ```powershell
   flask --app app init-admin
   ```

   Jalankan ulang perintah ini jika username atau password admin di `.env` baru saja diubah.
7. Jalankan server Flask:

   ```powershell
   flask --app app run --host 127.0.0.1 --port 5000
   ```

8. Buka browser dengan alamat:
   - Halaman absensi/kamera: <http://127.0.0.1:5000/attendance>
   - Login admin: <http://127.0.0.1:5000/admin/login>

Keterangan:

- Jangan tutup jendela PowerShell yang menjalankan server selama aplikasi dipakai.
- Untuk menghentikan aplikasi, tekan `Ctrl+C` pada jendela PowerShell tersebut.
- Browser harus mengizinkan penggunaan kamera. Gunakan `localhost` atau `127.0.0.1` agar izin kamera dapat diproses dengan aman.
- Pastikan kedua model berada di folder `private_models` atau sesuai nilai `FACE_MODEL_DIR` pada `.env`.

## Prasyarat

- Windows 10/11 (instruksi ini memakai PowerShell), Python **3.10 64-bit** direkomendasikan. Python 3.11 juga dapat digunakan; OpenCV dan NumPy dipasang dari wheel.
- MySQL Server 8.0+, browser modern dengan webcam, dan koneksi internet saat pemasangan dependensi serta pemuatan Bootstrap/Chart.js dari CDN.
- Webcam harus diizinkan browser. `localhost` dianggap konteks aman oleh browser modern.

Pengenalan wajah menggunakan ONNX YuNet untuk deteksi dan ONNX SFace untuk embedding melalui API resmi OpenCV. Ini menghindari kompilasi `dlib` dan paket `face_recognition` yang sering sulit pada Windows.

## Instalasi Windows

1. Pasang Python 3.10 x64 dan MySQL Server 8.0. Saat instalasi MySQL, simpan password akun database yang akan dipakai.
2. Buka PowerShell pada folder proyek ini dan buat environment:

   ```powershell
   py -3.10 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

   Jika PowerShell menolak aktivasi, jalankan `Set-ExecutionPolicy -Scope Process Bypass` pada jendela tersebut, kemudian ulangi aktivasi.

3. Jalankan MySQL Server (Windows Services, atau tombol **Start All** di Laragon). Pastikan port dan akun sesuai `.env`. Buat database dan tabel. Ganti `mysql` dengan path executable jika belum ada di PATH:

   ```powershell
   Get-Content .\schema.sql | mysql -u root -p
   ```

4. Salin `.env.example` menjadi `.env`. Isi password MySQL, secret key acak, username admin, dan password admin yang kuat. Ambil secret dengan `python -c "import secrets; print(secrets.token_hex(32))"`. Jangan commit `.env`.
5. Buat direktori model privat, lalu unduh model YuNet dan SFace dari repositori model resmi OpenCV Zoo. Model disimpan di luar `static` dan tidak disajikan melalui web:

   ```powershell
   New-Item -ItemType Directory -Force private_models
   Invoke-WebRequest "https://github.com/opencv/opencv_zoo/raw/refs/heads/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx" -OutFile "private_models/face_detection_yunet_2023mar.onnx"
   Invoke-WebRequest "https://github.com/opencv/opencv_zoo/raw/refs/heads/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx" -OutFile "private_models/face_recognition_sface_2021dec.onnx"
   ```

   Sesuaikan `FACE_MODEL_DIR` di `.env` bila menggunakan folder lain. Tanpa dua model ONNX, pengenalan dinonaktifkan dan server memberi pesan konfigurasi yang jelas.

6. Buat akun admin dengan hash Werkzeug (tidak ada password teks biasa di database):

   ```powershell
   flask --app app init-admin
   ```

   Perintah ini membaca `ADMIN_USERNAME` dan `ADMIN_PASSWORD` dari `.env`. Bila dijalankan ulang, hash password dari `.env` diperbarui.

7. Mulai aplikasi:

   ```powershell
   flask --app app run --host 127.0.0.1 --port 5000
   ```

   Buka `http://127.0.0.1:5000`. Halaman kamera ada di `/attendance`, admin di `/admin/login`.

## Menggunakan aplikasi

1. Masuk sebagai admin, buka **Pengguna**, pilih **Daftarkan wajah**. Minta persetujuan pemilik wajah sebelum mengambil gambar. Ambil setidaknya tiga sampel dengan sedikit variasi arah kepala/pencahayaan, centang pernyataan persetujuan, lalu simpan. Browser akan meminta izin kamera.
2. Di halaman **Absensi**, aktifkan kamera, tempatkan satu wajah di panduan, dan gerakkan kepala sedikit ke kiri/kanan saat diminta. Hasil dan status Hadir/Terlambat akan muncul otomatis. Frame hanya dikirim ke server untuk inferensi dan tidak disimpan sebagai foto.
3. Admin dapat mengubah profil, mendaftarkan ulang embedding, atau menghapus pengguna. Penghapusan menghapus embedding dan absensinya melalui foreign key cascade.
4. Dashboard menampilkan ringkasan harian, grafik tujuh hari, jam masuk/batas terlambat, pencarian nama/NIM/kelas, dan unduhan CSV. Jumlah belum hadir dihitung dari pengguna tanpa catatan pada hari tersebut; tidak dibuat baris absensi palsu berstatus Tidak Hadir.

## Konfigurasi

Lihat semua opsi di `.env.example`. `FACE_MATCH_THRESHOLD` mengatur jarak embedding Euclidean SFace; default `1.128` mengikuti ambang jarak L2 dalam implementasi OpenCV Zoo. Kalibrasikan dengan sampel pengguna dan kondisi kamera yang nyata. Ambang lebih kecil lebih ketat dan dapat meningkatkan false rejection. Jam masuk dan batas terlambat dapat disetel langsung, atau atur selisihnya di dashboard dengan input menit berlangkah 1 menit. Keduanya boleh berada pada jam yang sama bila menit batas terlambat lebih besar; status Terlambat mulai tepat pada menit batas tersebut. Keduanya juga dapat diatur dari dashboard. Zona waktu default `Asia/Jakarta`.

## Batasan keamanan dan privasi

- Embedding wajah adalah data biometrik sensitif dan disimpan sebagai JSON pada kolom privat MySQL. Endpoint publik tidak pernah mengembalikannya. Batasi hak akses MySQL, amankan disk/backup, batasi admin, dan gunakan HTTPS bila aplikasi diakses selain loopback.
- Mekanisme liveness meminta gerakan posisi kepala teramati di beberapa frame. Ini penghalang sederhana untuk foto cetak diam, tetapi dapat dilewati video replay atau serangan yang lebih canggih; bukan verifikasi liveness yang kuat. Untuk deployment berisiko, gunakan sensor/depth atau vendor liveness tervalidasi.
- Model dan embedding bersifat sensitif, tetapi contoh ini tidak mengenkripsi embedding pada tingkat aplikasi. Lindungi MySQL dan file backup serta buat prosedur penghapusan data. Jangan pakai data wajah tanpa persetujuan.
- Anti-CSRF aktif untuk permintaan perubahan state. Cookie session HTTP-only dan SameSite Lax. Batasi aplikasi ke `127.0.0.1` untuk penggunaan laptop lokal.
- Status Tidak Hadir hanya ringkasan turunan dashboard. Unique key MySQL `(user_id, attendance_date, session_id)` menjamin paling banyak satu check-in harian per pengguna.

## Diagnostik

- **Kamera tidak terbuka:** gunakan `http://localhost`/`http://127.0.0.1`, izinkan kamera di browser, tutup aplikasi lain yang memakai webcam, lalu muat ulang.
- **`Model wajah belum tersedia`:** pastikan kedua berkas ONNX berada di `FACE_MODEL_DIR` yang disetel di `.env` dan nama filenya tepat.
- **Tidak cocok / wajah unknown:** gunakan pencahayaan depan yang rata, posisi wajah cukup besar, daftarkan ulang beberapa sampel, lalu uji threshold sedikit demi sedikit. Hindari melonggarkan ambang tanpa kalibrasi karena false accept meningkat.
- **Database gagal:** pastikan MySQL berjalan, database/schema sudah dibuat, dan seluruh nilai `DATABASE_*` dalam `.env` sesuai. Koneksi diuji ketika endpoint dipakai.
- **OpenCV gagal dipasang:** gunakan Python 3.10 atau 3.11 x64 dalam virtual environment baru, upgrade pip, dan pasang ulang requirements. Tidak perlu memasang `dlib`.
- **Aset Bootstrap/grafik tidak termuat:** halaman memuat Bootstrap Icons, Bootstrap CSS/JS, dan Chart.js dari jsDelivr; koneksi internet diperlukan.

## Struktur

`app.py` dan `config.py` menjalankan aplikasi; `routes/` memisah halaman/API; `services/` berisi inferensi wajah dan aturan check-in; `db.py` menangani koneksi; `templates/` dan `static/` berisi UI; `schema.sql` menyiapkan MySQL; `tests/` menguji aturan duplikasi. `private_models/` dibuat lokal dan tidak masuk folder web.
