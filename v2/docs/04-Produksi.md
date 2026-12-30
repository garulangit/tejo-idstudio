# Produksi, pemulihan dan cetak

## Proyek yang bisa dilanjutkan

- Model minimum terdiri atas project, employee, attendance, session, capture, asset, approval_revision, template_version, import_row, job, artifact dan audit_event. Kunci unik employee adalah pasangan project_id dan nik TEXT. Satu approval aktif per orang per proyek. Foreign key mencegah penautan lintas proyek atau kru. Foto asli immutable. Gunakan ID internal aman untuk direktori, hindari nama ilegal Windows, path terlalu panjang dan tabrakan saat sanitasi NIK.
- Satu tindakan persetujuan menulis revisi, pointer aktif dan job idempoten dalam satu transaksi setelah asset masuk secara tahan gangguan. Kunci render mencakup revisi, digest foto, data cetak, crop, font, versi template, renderer, format dan DPI. Job lama yang terlambat tidak boleh menimpa hasil baru. Batas memori dan disk, pause, retry dan lanjutkan hanya yang belum berhasil.
- File dan DB tidak atomik bersama. Gunakan staging dan jurnal, flush, rename pada volume sama serta rekonsiliasi file yatim, job running, render parsial dan sesi terbuka saat startup. Setelah mati listrik tampilkan waktu simpan terakhir dan progres aktual. Jangan memasangkan otomatis file lama ke sesi baru. Jangan menandai selesai sebelum bukti valid di disk. Jika disk penuh hentikan penerimaan baru dengan pesan yang jelas.
- Sediakan backup konsisten melalui SQLite online backup atau snapshot yang dikoordinasikan, salin foto, manifest hash, versi template dan konfigurasi, uji pemulihan ke folder baru. Jangan menyalin hanya file DB saat WAL aktif. Simpan salinan cadangan bergilir dan tawarkan tujuan drive lain. Jangan menaruh proyek di folder EXE atau folder sinkronisasi cloud secara default. Tanpa upload. Redaksi log, batasi data pribadi pada file proyek dan keluaran yang diperlukan.
- Contoh penerimaan lintas hari adalah selesai 120 dari 600, tutup, buka lagi dan lanjut hingga 255, hentikan paksa, buka dan selesaikan 345 sisanya. Hitung NIK yang disetujui terpisah dari jumlah hasil yang sudah siap cetak.

## Desain

Gunakan renderer/mapping.json sebagai acuan aktif. PDF kosong dan font berada di renderer/Templates. Board adalah IDBoard-v11.pdf, verifikasi hash terhadap board-v11.json dan docs/Board-v11.md. Bila ditemukan revisi lampiran lainnya, audit ukuran, koordinat, font dan bukti visual sebelum menjadikannya preset baru. Pertahankan versi yang sudah dipakai proyek lama.

- ID Card depan memakai foto, Nama Cetak atau Nama, Jabatan dan ID + spasi + NIK. Poppins Bold dan Regular. Belakang statis satu master, jaga QR asli tanpa regenerasi. ID Board memakai foto, nama dan jabatan tanpa NIK dinamis. Bingkai foto pada Board digambar satu kali, sedangkan depan sudah memiliki bingkai.
- Halaman depan sekitar 84,355 × 129,872 mm dan board 190,906 × 129,881 mm. Gunakan angka presisi mapping untuk setiap halaman. Jangan paksa ke ukuran kartu bank. Overlay di atas PDF asli, jangan meraster seluruh PDF. Pertahankan MediaBox, TrimBox, rotasi, artwork dan warna asli. Jangan menambah bleed, mengubah QR, mengklaim PDF/X atau seluruh keluaran CMYK tanpa pembuktian. Uji cetak aktual 100% sebelum pesanan penuh.
- Impact reguler yang sah diperlukan secara lokal untuk Board produksi. Periksa file, glyph dan hak embedding. Jangan mendistribusikan Impact. Oswald Bold hanya untuk simulasi berpenanda. Saat Impact tidak ada, simpan foto dan render depan, tandai Board tertahan. Jangan loloskan hasil simulasi ke cetak. Nama panjang mengecil hingga batas aman. Jika tetap tidak muat, minta Nama Cetak tanpa memotong otomatis.
- Koreksi orientasi EXIF. Crop cover tanpa distorsi, simpan transformasi terpisah untuk kedua desain dan jaga file asli. Periksa PPI efektif sesudah crop. Beri tanda jika di bawah 300. Opsi hapus latar lokal hanya jika aset model berizin tersedia, nonaktif secara default, selalu bisa kembali ke asli. Jangan menerapkan retouch identitas.

## Ekspor

Pilihan semua siap, sebagian terpilih atau hanya revisi yang berubah. PDF master, JPEG kualitas tinggi dan PNG 300 dpi per NIK untuk depan dan board. Hasil belakang cukup satu salinan statis per format. Tawarkan PDF gabungan depan, gabungan Board, dan opsi selang-seling depan-belakang yang diuji orientasinya. Untuk N orang valid periksa N depan, N board, 1 master belakang dan 2N halaman pada opsi duplex. Rekonsiliasi urutan dengan NIK di manifest internal.

Tombol Buat ZIP Percetakan menulis ke folder lokal pilihan dengan allowlist hasil final yang dipilih dan petunjuk jumlah serta ukuran cetak. Simpan rekap NIK, daftar konflik dan status produksi di luar ZIP vendor. Jangan masukkan database, sumber foto, data absensi, CSV master, folder simulasi, file sementara, font lepas, SDK atau log. Mulai 2.2 nama berkas per kru memuat nama master, NIK asli dan jabatan. Batasi akses arsip vendor sesuai isi identitas. Sediakan validasi disk, streaming ZIP64 bila dibutuhkan, progres, batalkan dengan aman, verifikasi arsip sebelum rename dan Buka Folder. Jangan menyatakan 600 selesai bila masih ada job gagal. Minta persetujuan jelas untuk paket parsial beserta jumlah yang dikecualikan.

## Pemilihan berkas sejak 2.2

PDF ID Card depan per kru dipilih saat belum ada preferensi. Setiap format tiap desain adalah satu jenis. Satu pilihan menempatkan seluruh berkas di akar ZIP. Lebih dari satu pilihan memakai satu subfolder untuk tiap jenis. Cetak.txt selalu di akar. PDF siap cetak dipakai apa adanya. JPG dan PNG serta dokumen gabungan dibuat hanya ketika diminta.

Nama per kru mengikuti `idcard-<nama>-<nik>-<jabatan>.<format>` atau `idboard-<nama>-<nik>-<jabatan>.<format>`. Teks selain NIK dinormalisasi ke NFC. Pemisah dan tanda baca menjadi tanda hubung. Nama dan jabatan masing-masing dibatasi 44 karakter dan 80 byte UTF-8 untuk jalur berkas, tanpa mengubah isi desain. Benturan setelah normalisasi dan pelipatan kapital membatalkan seluruh paket.

Lihat [hasil verifikasi 2.2](2.2/EKSPOR.md) dan [panduan](../README.md).
