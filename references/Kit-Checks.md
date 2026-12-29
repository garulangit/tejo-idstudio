# Uji awal, hanya kit

Linux Python 3.12. Perintah python tools/check_kit.py memeriksa hash dan halaman tiga PDF, 600 NIK, 1.800 baris teks, transaksi SQLite, backup, dan satu pasangan preview. Perintah python tools/bench_renderer.py --workers 4 menguji 600 input JPEG berupa pola bernomor, dua desain per NIK, baca ulang PDF, periksa teks dan dimensi lalu decode JPG dan PNG. Hasil ada di renderer-benchmark.json. Waktu spesifik lingkungan ini. Font board simulasi Oswald Bold. Tidak ada foto asli dalam tes.

npm ci dan npm audit pada lockfile dasar telah dijalankan. Pengunduhan Chromium dari CDN Playwright di sesi persiapan menerima HTTP 403. Ulangi pada runner yang mendukung. Belum ada shell desktop, UI final, pengujian aplikasi penuh, installer Windows, pengujian kamera atau proof cetak. QA aplikasi harus dibuat di fase berikutnya.
