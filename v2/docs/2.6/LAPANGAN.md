# Lembar uji lapangan Tejo Card Studio 2.6.0

**Status awal — NOT RUN untuk seluruh 11 skenario fisik.** Isi satu salinan lembar ini per kombinasi paket, PC, jalur kamera dan printer. Bos memutuskan penerimaan setelah meninjau bukti. Hasil CI dicatat terpisah di [QA](../../QA.md).

| Identitas pengujian | Isi sebelum mulai |
|---|---|
| Tanggal, operator, pemeriksa | ____ |
| SHA commit, nomor run PR, SHA-256 ZIP bagian dalam | ____ |
| PC, Windows x64 dan build, monitor, resolusi, skala | ____ |
| Model kamera, firmware, lensa, kabel, port USB | ____ |
| Jalur terpilih dan aktual, versi EDSDK bila dipakai | ____ |
| Setelan foto semula, kualitas JPEG, dimensi piksel yang diharapkan | ____ |
| Printer, driver, sisi balik, kertas, pembaca QR, referensi QR yang disetujui | ____ |
| Lokasi bukti lokal, nomor temuan, waktu pengujian ulang | ____ |

## Persiapan dan pencatatan

1. Siapkan salinan proyek terpisah untuk uji kamera asli, 10 NIK uji bertipe teks dan pola subjek yang mudah dibedakan. Jangan gunakan data penumpang atau foto kru sungguhan di laporan. Jangan mengunggah foto, DLL atau data pribadi ke GitHub.
2. Ikuti [panduan operator](../../README.md). Gunakan paket utuh pada folder lokal yang bisa ditulis. Sediakan Impact reguler berlisensi untuk Board dan kartu memori khusus uji. Cadangkan data sebelum simulasi gangguan. Jangan mencabut media penyimpanan saat ditulis.
3. Isi hasil tiap baris dengan **PASS**, **FAIL** atau **NOT RUN**, angka pengamatan, kode galat dan rujukan bukti. Catat kendala jika belum diuji. Bila terjadi salah NIK, jepret ganda, hasil rusak atau kehilangan data, hentikan rangkaian dan pertahankan bukti. Tutup sesi sebelum mencoba ulang.
4. Untuk verifikasi aplikasi, lakukan pengujian tanpa **Mode latihan** pada proyek uji. Hanya tahap pengenalan antarmuka yang boleh memakai simulator. Catat jalur aktual dan ulangi pemeriksaan kamera untuk setiap jalur yang akan dipakai.

## Skenario wajib

| ID | Langkah operator | Hasil yang diharapkan | Hasil aktual dan bukti |
|---|---|---|---|
| L01 · Dupleks dan QR | Di Produksi pilih dua NIK siap cetak yang berbeda. Centang hanya **PDF gabungan Dupleks**. Periksa PDF 4 halaman. Cetak bolak-balik ukuran aktual 100% tanpa penyesuaian otomatis. Balik kedua lembar dan pindai kedua QR. Bandingkan dengan master resmi. | Depan A, belakang master, depan B, belakang master. Nama, foto dan NIK cocok. Kedua sisi tegak dan selaras, tanpa bagian terpotong. Ukuran mengikuti PDF, sekitar 84,36 × 129,87 mm. Kedua QR menghasilkan isi yang disetujui. | NOT RUN · ukuran ____ mm · sisi balik ____ · QR ____/2 · bukti ____ |
| L02 · PC bersih offline | Di PC lain siapkan artifact, SHA256SUMS.txt dan ZIP resmi Canon **EDSDK 13.20.10 Windows**. Di Windows x64 tanpa EOS Utility, Python, Node atau SDK terpasang, putus internet. Cocokkan hash, ekstrak seluruh portable ke folder baru dengan spasi, buka EXE. Coba Foto Manual. Di Pengaturan impor ZIP resmi tanpa membongkarnya, tutup dan buka lagi. Pilih EDSDK, lakukan Uji Live View. | Aplikasi berjalan tanpa unduhan atau instalasi alat pengembangan. Foto Manual dapat dibuka. Versi 13.20.10 terverifikasi dan tetap tersedia setelah buka ulang. Kamera tersambung lewat EDSDK, tanpa presensi uji. | NOT RUN · hash ____ · versi ____ · galat ____ · bukti ____ |
| L03 · USB saat Live View | Buka satu NIK uji. Saat gambar bergerak, cabut kabel data tanpa menekan Spasi. Biarkan terputus sampai percobaan berhenti. Catat pesan, jumlah percobaan dan jepretan. Sambungkan kembali secara manual. Ulangi dengan kabel dipasang saat percobaan berlangsung. | Operator melihat galat dan dapat memulihkan sambungan. Maksimal 3 percobaan otomatis per gangguan. Setelah gagal, tersedia tombol sambung manual. NIK tetap sama, 0 jepretan, 0 kandidat baru. | NOT RUN · kode ____ · percobaan ____/3 · jepret ____ · bukti ____ |
| L04 · USB saat transfer | Gunakan NIK lain. Tekan Spasi sekali lalu cabut kabel data selama **Menunggu JPEG…** sebelum transfer selesai. Tunggu sampai galat atau batas waktu. Periksa kandidat, Tinjau dan presensi. Periksa juga NIK berikutnya setelah koneksi pulih. Jika transfer sudah selesai sebelum dicabut, catat dan ulangi uji dengan NIK uji lain. | Pesan jelas. Satu perintah saja, tanpa pengulangan jepret otomatis. JPEG parsial dan frame Live View tidak masuk sebagai foto. Berkas terlambat tidak tertaut ke orang berikutnya. Operator memeriksa NIK sebelum mengambil ulang. | NOT RUN · kode ____ · jepret ____ · kandidat tidak sah ____ · bukti ____ |
| L05 · Sepuluh kru | Gunakan proyek uji baru tanpa presensi. Jalankan 10 sesi sesuai tabel di bawah. Tunjukkan penanda berbeda setiap sesi, jepret sekali, periksa kedua desain dan simpan. Segera lanjutkan tanpa menunggu render per orang. Tunggu antrean habis, buka ulang proyek, periksa semua hasil. | 10 NIK, 10 hadir, 10 foto unik, 10 persetujuan aktif, 10 pekerjaan tuntas, 20 desain cocok, 0 tertukar, 0 tertahan. Tanpa Impact yang sesuai, catat Board tertahan dan jangan meluluskan baris ini. | NOT RUN · hadir ____ · tuntas ____/10 · sisa ____ · salah NIK ____ · bukti ____ |
| L06 · Resolusi semula | Kembalikan ukuran dan kualitas JPEG pada kamera ke setelan semula sebelum resolusi pernah diturunkan. Di Foto → Kamera Live sebelum memilih NIK, jalankan **Uji Live View** tiga kali. Catat angka panel. Pilih NIK, gerakkan subjek, ambil foto dan bandingkan dimensi JPEG asli dengan harapan. | Panel melaporkan kamera fisik, fps dan KB/frame. Gerak dapat diikuti dengan mulus untuk framing. JPEG hasil jepret beresolusi penuh. Bos menilai kelancaran fisik secara terpisah dari ambang CI. | NOT RUN · fps ____ / ____ / ____ · KB ____ / ____ / ____ · JPEG ____ × ____ px · bukti ____ |
| L07 · DPI 100% | Pilih skala Windows 100%, buka ulang EXE. Jalankan urutan tampilan di bawah. | Dua tema lulus, teks terbaca, kontrol utama dapat dipakai dan tidak bertumpuk. | NOT RUN · resolusi ____ · gelap ____ · terang ____ · bukti ____ |
| L08 · DPI 125% | Ulangi urutan pada skala Windows 125% dan catat resolusi aktual. | Dialog, pratinjau dan tombol utama tetap terjangkau dalam dua tema. | NOT RUN · resolusi ____ · gelap ____ · terang ____ · bukti ____ |
| L09 · DPI 150% | Ulangi pada skala Windows 150%, termasuk buka dan tutup **Kontrol** pada layar sempit. | Tidak ada pemotongan tombol atau gulir horizontal tak disengaja. Daftar dan dialog dapat digulir sampai akhir. | NOT RUN · resolusi ____ · gelap ____ · terang ____ · bukti ____ |
| L10 · Baterai rendah | Pakai baterai uji berdaya rendah yang masih aman. Sambungkan ulang, cek indikator kamera dan persentase aplikasi bila tersedia. Uji Live View. Jika kamera berhenti merespons, catat pesan, ganti baterai dengan aman lalu sambungkan lagi. | Persentase terbaca bila dikirim perangkat. Galat terlihat jika sambungan terputus. Tidak ada jepret otomatis atau kehilangan hasil tersimpan. Catat bila jalur tidak melaporkan persentase. | NOT RUN · daya kamera ____ · aplikasi ____ · pesan ____ · bukti ____ |
| L11 · Kartu penuh | Siapkan kartu uji penuh tanpa menghapus data pengguna. Pasang saat kamera mati. Pilih NIK uji, coba sekali. Catat lokasi simpan dan pesan perangkat. Ganti kartu dengan aman dan periksa sesi sebelum mencoba lagi. | Jika kamera menolak, pesan mengarahkan operator memeriksa kartu, tanpa kandidat palsu atau jepret ganda. Bila transfer langsung ke PC tetap berhasil, verifikasi JPEG dan catat penolakan kartu **NOT RUN** sampai benar-benar terjadi. | NOT RUN · target simpan ____ · kode ____ · jepret ____ · bukti ____ |

**Urutan tampilan L07–L09.** Ulangi di tema gelap dan terang. Periksa Proyek, Data Kru, Foto, diagnostik, Jepret, Simpan & lanjut, Tinjau, Produksi dan dialog ekspor dengan 12 pilihan. Periksa fokus dengan Tab, akses tombol **Pilih folder & ekspor**, lalu batalkan. Cek Pengaturan dan versi 2.6.0 di Tentang.

## Rekonsiliasi L05

Catat penanda subjek sebelum jepret. Setelah buka ulang, cocokkan foto asli, NIK dan hasil terhadap catatan awal, terlepas dari urutan berkas. Gunakan nilai hash asli bila tersedia. Board menampilkan nama dan jabatan, sehingga pencocokan juga memakai foto dan identitas sesi.

| NIK uji | Penanda awal | JPEG atau SHA-256 | ID Card | ID Board | Hasil |
|---|---|---|---|---|---|
| 000001 | ____ | ____ | ____ | ____ | NOT RUN |
| 000002 | ____ | ____ | ____ | ____ | NOT RUN |
| 000003 | ____ | ____ | ____ | ____ | NOT RUN |
| 000004 | ____ | ____ | ____ | ____ | NOT RUN |
| 000005 | ____ | ____ | ____ | ____ | NOT RUN |
| 000006 | ____ | ____ | ____ | ____ | NOT RUN |
| 000007 | ____ | ____ | ____ | ____ | NOT RUN |
| 000008 | ____ | ____ | ____ | ____ | NOT RUN |
| 000009 | ____ | ____ | ____ | ____ | NOT RUN |
| 000010 | ____ | ____ | ____ | ____ | NOT RUN |

## Penutupan oleh Bos

- PASS ____/11, FAIL ____/11, NOT RUN ____/11. Temuan dan uji ulang ____.
- Audit Muse ____ · keputusan Bos ____ · tanggal ____ · revisi yang diperiksa ____.
- **Terbuka** — izin adaptasi logo Trans Jogja. Rujukan izin atau tindak lanjut ____.
- **Terbuka** — penerimaan EXE tanpa tanda tangan atau kebutuhan signing. Keputusan dan kebijakan TI ____.

Simpan hasil di lokasi internal. Jangan menyatakan aplikasi siap produksi selama uji lapangan belum dinyatakan lulus oleh Bos.

| Langkah | Harapan | Aktual | Bukti | Status |
|---|---|---|---|---|
| Migrasi salinan nyata | UID, foto, kehadiran cocok | — | — | NOT RUN |
| Tukar NIK lalu undo | Foto tetap milik kru | — | — | NOT RUN |
| Crop manual dan AI | Tinjau dua bidang | — | — | NOT RUN |
| Cetak | Ukuran, warna, QR, dupleks dan UUID terbaca | — | — | NOT RUN |

## Pemeriksaan privasi sebelum memakai data kru

| Langkah | Harapan | Hasil dan bukti |
|---|---|---|
| Gunakan proyek sintetis privat dengan folder induk yang dapat dibaca akun Windows kedua biasa. Terapkan crop B dua kali dari A, matikan Auto Center dan urungkan. | Setujui terkunci saat mati, Undo kembali ke A, hanya dua titik crop di proyek. | NOT RUN |
| Dari akun kedua baca file kontrol di induk, lalu coba buka database, manifest, foto dan hasil pada proyek serta cadangan. Cek juga akses efektif cadangan lama tanpa membuka data pribadi. | File kontrol terbaca, data privat tidak dapat dibaca. | NOT RUN |
| Dari akun operator pulihkan titik crop dan cadangan lengkap ke folder baru. | UID, NIK, foto dan crop sesuai titik yang dipilih. | NOT RUN |
