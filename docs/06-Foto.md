# Pemrosesan pasfoto

Jaga JPEG asli persis seperti sumber. Buat preview ringan dengan orientasi EXIF yang benar. Pilihan foto memakai ID dan hash. Terapkan pemrosesan pada salinan resolusi penuh. Validasi crop menggunakan dimensi setelah rotasi. Buang GPS, serial kamera, EXIF dan thumbnail tersembunyi dari keluaran vendor. Untuk PNG transparan, komposit pada matte putih sebelum masuk frame kecuali template menentukan lain.

Gunakan OpenCV untuk mendeteksi area wajah lokal dan memperkirakan crop kepala-bahu. Satu wajah jelas memberi usulan dengan margin di atas kepala. Jangan lakukan pencocokan identitas. Untuk lebih dari satu wajah, tidak ada wajah, kabur atau resolusi rendah, tandai tinjauan manual. Selalu izinkan geser, zoom, reset, koreksi rotasi, foto ulang dan pratinjau per desain. Simpan crop terpisah sebagai fraksi koordinat foto terorientasi, jangan mengubah sumber. Periksa PPI efektif tiap desain. Preview dan ekspor memakai transformasi yang sama.

Remove background adalah opsi lokal yang bisa dimatikan. Gunakan model yang boleh didistribusikan, cek lisensi dan integritas, muat hanya dari disk. Bila model belum ada, jelaskan bahwa pengguna dapat menjaga background asli atau memilih paket model lokal. Jangan unduh otomatis ketika operator menjepret. Jangan manipulasi bentuk wajah. Tidak ada API unggah foto eksternal.
