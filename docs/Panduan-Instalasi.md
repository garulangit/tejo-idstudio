# Panduan instalasi
Kandidat pengujian Windows x64 untuk satu laptop. Cocokkan commit dan nomor run Actions dengan petugas TI. Ekstrak unduhan Actions dan periksa SHA256SUMS.txt menggunakan Get-FileHash -Algorithm SHA256 di PowerShell. Jangan jalankan berkas bila hash berbeda.
## Menyiapkan laptop
Siapkan ruang kosong setidaknya 22 GB untuk latihan 600 data beserta satu salinan pemulihan. Ukuran foto kamera dapat memerlukan ruang lebih banyak. Siapkan disk kedua untuk cadangan. Pasang Microsoft Edge WebView2 Runtime dan font Impact reguler berlisensi melalui TI. Pasang EOS Utility resmi dari Canon sebelum bekerja offline. Python dan Node tidak diperlukan.
## Installer atau portable
Gunakan TJ-ID-Studio-Setup sesuai kebijakan TI. Instalasi per pengguna di LocalAppData, tanpa hak administrator. Untuk portable, ekstrak seluruh TJ-ID-Studio-Portable ke folder lokal dan jalankan TJ-ID-Studio.exe di dalamnya. Jangan memindahkan EXE sendirian. Jalankan dengan --diagnostics untuk uji sintetis. Jangan melewati peringatan keamanan perangkat.
## Data dan pembaruan
Gunakan satu instance. Pilih folder data lokal khusus di luar folder aplikasi, tanpa sinkronisasi cloud. Desktop 1.1 mengingat lokasi terakhir per akun Windows. Gunakan folder cadangan terpisah. Jika WebView2 tidak terdeteksi, browser lokal dibuka dan dialog pengendali harus dibiarkan terbuka hingga selesai.
Buat backup dan uji restore sebelum memperbarui. Saat pertama membuka basis v1.0, aplikasi juga membuat ZIP di Backups sebelum migrasi skema 2. Untuk kembali ke 1.0 pulihkan ZIP asli sebelum pembaruan dalam folder baru menggunakan EXE lama. Jangan buka DB skema 2 di v1.0. Tutup studio, instal versi baru atau ekstrak portable ke lokasi baru. Uninstall melalui Pengaturan Windows hanya menghapus program. Jangan hapus folder kegiatan. Simpan paket lama untuk membuka cadangan dengan versi master yang sama.
## Sebelum digunakan
Uji dua sesi R50, pemulihan, warna dan proof cetak pada ukuran 100%. Hanya gunakan untuk produksi setelah penanggung jawab menerima bukti T01 hingga T12.
