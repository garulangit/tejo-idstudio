# Ekspor vendor

Pisahkan produksi dari arsip. Berikan pilihan PDF, JPG, PNG, kombinasi, satu kru, filter atau semua yang lolos. Default hasil individual PDF dengan desain asli, JPEG berkualitas tinggi dan PNG 300 dpi. Pertahankan ukuran fisik, font tertanam untuk teks dinamis dan grafik vektor master. Jangan ikutkan watermark simulasi pada produksi. Jangan cetak ke printer otomatis.

Struktur paket lengkap untuk N orang yang disetujui

- ID_CARD/DEPAN/{PDF,JPG,PNG}/<nik>.<ext> dan ID_BOARD/{PDF,JPG,PNG}/<nik>.<ext>. Total 6N.
- ID_CARD/BELAKANG/IDCard_Back.pdf satu salinan byte-identik. Sediakan JPG/PNG belakang bila vendor meminta.
- PDF_GABUNGAN/IDCard_Depan.pdf dan PDF_GABUNGAN/IDBoard.pdf masing-masing N halaman dalam urutan NIK yang sama. Mode duplex opsional menghasilkan PDF 2N berselang-seling depan dan belakang. Jangan membalik orientasi tanpa persetujuan vendor. Jangan tentukan imposisi A4 sendiri.
- Sertakan petunjuk percetakan ringkas tentang ukuran, jumlah, orientasi, sisi balik dan urutan. Rekap internal XLSX, data presensi, DB, foto sumber, metadata EXIF dan log tetap di kantor. Gunakan daftar jalur yang diizinkan untuk membentuk ZIP baru, jangan ZIP direktori project.

Buat snapshot tetap dari ID persetujuan, revisi identitas, crop, hash foto, font, template dan renderer. Urutkan deterministik. Tolak duplikat dan output tertinggal. Bila ada yang belum siap, ekspor parsial hanya sesudah pengguna melihat jumlah dan setuju. Jangan menganggap 600 selalu wajib. Untuk 600 yang lolos, cek 3.600 file individual, satu belakang dan dua PDF gabungan. Hitung SHA-256 tiap hasil, lokasi dan halaman pada manifest internal. Tulis atomik ke folder versi baru, gunakan ZIP64 bila dibutuhkan. Periksa ruang disk dan tulis kemajuan, dukung batal dan lanjutkan tanpa merusak hasil lama.

Hemat memori dengan worker terbatas. Gunakan kembali gambar dasar PDF antarhalaman supaya backend tidak menggandakan seluruh aset untuk 600 halaman. Validasi ZIP CRC, jalur unik case-insensitive, ekstensi, ukuran piksel, halaman, jumlah NIK, versi, QR dan font. Verifikasi referensi tercetak dari teks atau render visual. Tolak paket bila salah identitas, rusak atau ada preview. Uji cetak satu pasang pada 100% dan dokumentasikan sebelum memberi label final.
