# Tejo Card Studio 2.6.0 · Kandidat internal

Auto Center CPU tersedia di Pengaturan dan Tinjau. Lihat [panduan operator](docs/2.6/CATATAN-RILIS.md), [kontrak crop](contracts/auto-center.md) dan [sumber komponen AI](ai/SUMBER.md). Dua ZIP dengan versi sama dapat berasal dari build berbeda. Cocokkan SHA-256 dengan run terbaru PR.

[Editor dan transfer template](docs/2.6/CATATAN-RILIS.md) · [Uji lapangan](docs/2.6/LAPANGAN.md) · [Identitas dan koreksi](docs/2.5/CATATAN-RILIS.md)

# Tejo Card Studio 2.5.0 · Pengujian internal

[Panduan koreksi dan migrasi](docs/2.5/CATATAN-RILIS.md) · [Uji lapangan](docs/2.5/LAPANGAN.md). Bukti versi terdahulu di bawah ini bersifat historis.

# Tejo Card Studio 2.4.0

Panduan operator · Windows x64 · Evaluasi internal

[Catatan rilis dan tampilan 2.4](docs/2.4/CATATAN-RILIS.md) · [Lembar uji lapangan](docs/2.4/LAPANGAN.md) · [Verifikasi paket](QA.md)

Gunakan salinan proyek dan catat hasil lapangan sebelum mempertimbangkan penggunaan produksi. Dokumen dan contoh layar tersedia di dalam paket, termasuk saat PC offline.

## Instalasi

Buka [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml), pilih run hijau pada revisi 2.4 yang diuji lalu Artifacts → TJ-ID-Studio-v2.4-win-x64-portable. Ekstrak unduhan. Bandingkan nilai berikut dengan SHA256SUMS.txt sebelum mengekstrak paket.

```powershell
Get-FileHash .\TJ-ID-Studio-v2.4-win-x64-portable.zip -Algorithm SHA256
```

Jika hash berbeda, hentikan pemasangan dan unduh ulang dari run yang sama. Untuk PC tanpa internet, siapkan paket yang sudah diverifikasi dan ZIP Canon EDSDK 13.20.10 resmi secara terpisah di media tepercaya. Cocokkan hash sekali lagi di PC tujuan. EOS Utility tidak diperlukan untuk Kamera Live.

Ekstrak ZIP bagian dalam seluruhnya ke folder lokal. Jalankan **Tejo Card Studio.exe** dari folder lengkap. Jangan memindahkan EXE sendirian. Paket CI tanpa tanda tangan digital, tanpa EDSDK dan tanpa Impact. Jika Windows memblokirnya, minta TI memeriksa asal, hash dan kebijakan aplikasi. Pertahankan proteksi Windows.

## Tampilan

Tema awal gelap. Klik ikon matahari atau bulan di kanan atas atau pilih **Pengaturan → Tampilan**. Preferensi lokal dipakai lagi saat membuka aplikasi di profil Windows yang sama. Gunakan **Ringkas menu** untuk memperlebar area kerja. Di layar sempit menu diringkas otomatis.

## Sesi pertama

1. **Proyek**. Lanjutkan proyek terakhir atau buka folder TJ-… yang lengkap. Uji versi baru dengan salinan atau pulihkan cadangan ke folder baru. Untuk proyek baru ketik nama dan pilih folder lokal yang bisa ditulis di luar aplikasi. Aktifkan **Mode latihan** hanya untuk simulasi. Ekspor percetakan dikunci selama latihan.
2. **Data Kru**. Unduh Master-Karyawan. Pilih XLSX dan gunakan kolom NIK bertipe teks agar `000001` tetap utuh. Impor master, periksa baris lalu **Proses semua valid**. Atau pilih **Tambah kru** dan isi NIK, nama, jabatan serta operator. Pilih **Sunting** untuk memperbarui data pada NIK yang sama. Contoh sintetis tersedia di [sample](https://github.com/garulangit/tejo-idstudio/tree/v2.4-production/v2/sample).
3. **Foto**. Pilih Kamera Live, Foto Manual atau Photo Merge. Untuk sesi perseorangan, cari NIK utuh lalu tekan Enter. Jika nama sama, pilih NIK dari tabel. Memilih kru di Foto mencatat kehadiran sekali meski sesi dibatalkan. Gunakan **Tinjau** untuk memeriksa hasil tanpa mencatat kehadiran baru.
4. Kamera Live menyambung otomatis untuk kru yang belum memiliki hasil. Tunggu gambar. Jika otomatis dinonaktifkan, tekan Enter pada tombol sambungkan. Tekan **Spasi** saat bidang foto terfokus. Untuk manual, pilih JPEG atau PNG. Periksa foto, nama, NIK, ID Card dan ID Board. Di layar sempit buka **Kontrol** untuk zoom, geser, putar atau pulihkan foto dan crop revisi terdahulu. Klik pratinjau atau fokuskan dengan Tab lalu tekan Enter untuk memperbesar. Esc menutup tampilan besar. Periksa kedua desain kembali.
5. Saat bidang foto terfokus, panah kiri/kanan memilih kandidat dan Spasi memotret ulang jika kamera siap. **Enter** atau **Simpan & lanjut** menyetujui pratinjau aktif. Tunggu pesan tersimpan. Fokus kembali ke pencarian. **Esc** menutup kontrol atau meminta pembatalan sesi. Foto yang belum terikat akan tersedia di **Tinjau** untuk dicocokkan manual.
6. **Produksi**. Tunggu status siap cetak. Jika Board tertahan, pasang Impact reguler berlisensi yang mengizinkan embedding. Buka ulang aplikasi lalu klik **Coba lagi**. Untuk hasil di bawah 300 ppi gunakan foto beresolusi lebih tinggi atau kurangi zoom. Foto disetujui bisa masih mengantre render.
7. Pilih cakupan pada **Produksi**, lalu klik **Buat ZIP percetakan**. Periksa jenis berkas dan jumlah kru. Klik **Pilih folder & ekspor** dan pilih direktori lokal.

## Memilih isi ZIP percetakan

Checklist ekspor tersedia sejak 2.2. Buka **Produksi → Buat ZIP percetakan**. Untuk uji bolak-balik, pilih dua kru yang berbeda. Hapus centang bawaan, pilih **PDF gabungan Dupleks**, lalu periksa estimasi dan daftar berkas sebelum memilih folder. Di paket hasil, buka dupleks.pdf dan cocokkan depan A, belakang, depan B, belakang. Cetak sampel pada ukuran aktual dan pindai QR di kedua lembar.

- **Semua siap** mencakup seluruh revisi aktif yang lolos verifikasi. **Terpilih** memakai NIK yang dicentang pada tabel. **Revisi berubah** mengambil hasil yang belum diekspor sejak persetujuan terakhir. Bila hanya sebagian kru masuk paket, centang persetujuan setelah memeriksa jumlah yang dilewati.
- Penggunaan pertama menyertakan **PDF ID Card depan per kru** dan petunjuk **Cetak.txt**. Tombol **Bawaan** mengembalikan pilihan itu. **Pilih semua** menyertakan seluruh 12 jenis. Estimasi ukuran ikut berubah sesuai pilihan. Nilai akhir bergantung pada foto dan kompresi.
- Untuk ID Card, ID Board dan satu master belakang, pilih PDF, JPG atau PNG sesuai kebutuhan. JPG dan PNG diraster pada 300 dpi. Opsi PDF gabungan memuat seluruh depan, seluruh Board atau dupleks depan lalu belakang bergantian. Cetak 100% dan periksa orientasi, ukuran serta QR pada satu lembar dahulu.
- Satu jenis berada langsung di dalam ZIP. Jika memilih beberapa jenis, tiap jenis memiliki subfolder. Contoh berkas per kru adalah `idcard-Simulasi-000001-Pramudi.pdf`. Nama, NIK dan jabatan terlihat oleh penerima. Bagikan ZIP hanya kepada percetakan yang dituju. Simpan berkas JSON di luar ZIP untuk rekonsiliasi internal.
- Setelah berhasil, aplikasi mengingat jenis berkas pada profil lokal. Pembatalan tidak mengubah preferensi. Menyalin hanya master belakang tidak menandai revisi kru sebagai diekspor. Untuk mengekspor format lain dari revisi yang sudah dikirim, gunakan **Semua siap** atau **Terpilih**.
- Jika muncul benturan nama, periksa data yang menghasilkan nama berkas sama setelah pembersihan. Koreksi data dan buat ulang paket. Bila isi proyek berubah saat dialog terbuka, buka ulang dialog untuk meninjau daftar terbaru. Gunakan **Batalkan ZIP** untuk menghentikan proses atau **Buka folder** setelah berhasil.

## Batch Photo Merge

Gunakan format Photo-Merge di **Foto → Photo Merge** untuk memasangkan daftar dan folder sekaligus, tanpa mencatat presensi. Contoh latihan memakai `Merge-3.csv` dan folder `sample`. Isi kolom PhotoPath dengan jalur di dalam folder pilihan atau kosongkan agar nama berkas dicocokkan persis dengan NIK. Periksa thumbnail dan NIK sebelum memilih **Proses semua valid**. Unduh koreksi untuk baris gagal. Jeda berlaku setelah kelompok berjalan. Lanjutkan atau buka kembali daftar dan folder yang sama setelah menutup aplikasi. Impor ulang identik tidak menambah revisi.

## Cadangan dan pemulihan

Di **Cadangan dan Pemulihan** pilih **Cadangkan sekarang** ke drive lokal lain. Setiap cadangan memakai direktori baru. Simpan beberapa generasi terpisah. Tutup aplikasi, buka lagi, pilih Pulihkan cadangan, pilih folder Cadangan-… lalu folder induk tujuan baru. Periksa jumlah, foto dan antrean render. Jangan menyalin SQLite saja saat aplikasi aktif. Setelah gangguan, buka proyek yang sama. Periksa foto tanpa persetujuan di kotak masuk dan ulangi pekerjaan gagal. Jangan mengirim file .part. Lokasi EOS harus dipilih lagi tiap membuka aplikasi.

## Kamera Live

Paket Windows memuat `resources/worker/canon/bridge.exe`. Anda dapat mencoba USB langsung tanpa EOS Utility dan tanpa SDK. Jalur Windows memakai perintah PTP Canon melalui Windows Portable Devices (WPD). Dukungan perintah tersebut bergantung pada driver dan firmware. Uji fisik R50 versi 2.4 pada setelan semula masih menunggu Bos.

### Persiapan kamera

1. Jika tombol bertuliskan **Sambungkan simulator**, selesaikan sesi latihan. Di Proyek pilih **Buat proyek kamera asli**, konfirmasi penyalinan dan pilih folder di luar proyek lama. Data master kru dan NIK disalin ke proyek terpisah. Foto, presensi dan hasil uji tetap di proyek lama. Untuk proyek baru, biarkan kotak latihan kosong.
2. Tutup EOS Utility termasuk launcher di tray, aplikasi webcam, Photos dan aplikasi lain yang memakai kamera. EOS Utility tidak perlu diinstal. Pakai satu EOS R50 standar, baterai cukup, lensa dan kartu memori siap. Mode foto P, satu jepretan, kualitas JPEG Large saja. Matikan koneksi nirkabel yang menghalangi USB.
3. Atur aplikasi koneksi USB kamera ke impor foto/kendali jarak jauh, keluar dari menu, lalu hubungkan kabel USB-C **data** langsung ke laptop. Hindari mode webcam dan hub. Pastikan kamera muncul di Device Manager → Portable Devices. Tidak perlu mengganti driver.
4. Di Foto → Kamera Live, sebelum memilih kru, pilih **USB Windows · tanpa SDK** dan klik **Uji Live View**. Setelah gambar pertama masuk, aplikasi mengukur aliran selama dua detik, menampilkan cuplikan dan menutup koneksi. Catat **fps** (jumlah frame baru yang diterima per detik) dan **KB/frame** (ukuran JPEG terakhir sebelum base64, 1 KB = 1.000 byte). Tes ini tidak menjepret, menyimpan foto atau mencatat presensi. **Uji simulator** hanya tersedia di proyek latihan dan hasilnya berlabel SIMULATOR.
5. Pilih kru atau cari NIK dan tekan Enter. Pastikan nama benar. Tunggu gambar bergerak atau klik **Sambungkan kamera**. Jika EDSDK dan kamera mendukungnya, gunakan **Fokus sekarang** dan daftar ISO di panel kontrol. Atur fokus pada subjek lalu klik **Jepret · Spasi**. Untuk fokus manual, siapkan fokus lensa dan matikan Autofokus. Jangan menekan shutter kamera bersamaan.
6. Tunggu unduhan JPEG resolusi penuh, periksa kedua desain dan NIK, lalu simpan. Bila perlu, ambil ulang sebelum menyimpan. Kamera diarahkan ke penyimpanan komputer selama sesi. Jangan mengandalkan salinan pada kartu. Akhiri sesi sebelum mencabut USB.

Jika **NO_DEVICE**, periksa kabel, mode USB dan daya. Filter USB khusus Canon 04A9:330D (EOS R50, tidak mencakup R50 V). Jika **BUSY**, tutup aplikasi lain dan menu kamera. Jika **EVF_TIMEOUT** atau **TIMEOUT**, tunggu transfer berhenti lalu sambungkan ulang. Jika **WPD**, **USB_PROPERTIES**, **USB_COMMAND** atau **UNSUPPORTED** tetap muncul, catat kodenya dan versi Windows serta firmware. Jalur USB tersebut bisa terhalang driver. Pilih EDSDK resmi jika tersedia. Aplikasi tidak mengganti koneksi yang gagal dengan gambar simulasi.

### Membaca hasil uji Live View sejak 2.3

Pertahankan setelan resolusi jepret kamera. Aplikasi hanya memperkecil pratinjau Live View yang lebih lebar dari 960 piksel. Foto yang disimpan tetap berasal dari transfer JPEG kamera. Untuk mengecek kelancaran, gerakkan subjek di depan kamera, lalu periksa dimensi JPEG setelah satu jepretan uji. Angka fps pada panel mengukur penerimaan frame. Kecepatan tampilan juga dipengaruhi oleh beban PC. Lihat [bukti uji sintetis dan langkah uji perangkat](https://github.com/garulangit/tejo-idstudio/blob/v2.4-production/v2/docs/2.3/LIVEVIEW.md).

Catat tiga hasil uji di L06. Bila kabel lepas saat Live View, periksa jalur dan tunggu hingga tiga percobaan sambung ulang selesai. Bila kabel lepas saat **Menunggu JPEG…**, jangan tekan Spasi lagi. Tunggu pesan hasil, periksa kandidat dan NIK, lalu sambungkan kembali secara manual. Frame terakhir di layar tidak dapat dipakai sebagai hasil jepret.

Jika baterai rendah, hentikan sesi dan siapkan baterai pengganti. Persentase muncul bila perangkat melaporkannya. Bila muncul **CARD**, periksa kartu setelah kamera aman dimatikan. Jangan memformat kartu berisi data yang belum dicadangkan.

### Canon EDSDK opsional

1. Dapatkan ZIP Windows Canon EDSDK 13.20.10 dari [portal pengembang Canon](https://developercommunity.usa.canon.com/) sesuai lisensi Anda. ZIP aplikasi standar tidak menyertakan SDK.
2. Ekstrak seluruh aplikasi ke folder yang dapat ditulis. Akhiri sesi, hentikan pemantauan EOS, lalu pilih **Pengaturan → Impor paket Canon SDK**. Pilih ZIP Canon asli tanpa membongkarnya.
3. Aplikasi memeriksa dua DLL x64 terhadap checksum versi yang diaudit dan menyimpan pasangan tersebut di `resources/worker/canon/runtime`. Jangan menyalin DLL dari sumber lain. Jika SDK_HASH atau SDK_ARCH muncul, periksa versi dan asal ZIP. Paket berbeda memerlukan audit ulang.
4. Di Kamera Live pilih **Otomatis**. Deteksi mendahulukan EDSDK terverifikasi lalu USB Windows. Pilih **Uji Live View** untuk menguji kamera tanpa presensi. Setelah gagal, periksa kode di pesan. Saat Live View terputus, sambungan diulang hingga tiga kali pada jalur yang sama. Transfer yang gagal tidak mengulang jepretan. Periksa subjek dan NIK sebelum memotret kembali.
5. Anda dapat memilih jalur spesifik saat terputus. Untuk EOS Utility, pilih Foto Manual dan pantau foldernya. Pilih berkas langsung jika pemantauan tidak digunakan. Selesaikan transfer sebelum berpindah.

### Verifikasi lapangan dan mode manual

- Isi [11 skenario dan rekonsiliasi 10 kru](docs/2.4/LAPANGAN.md) pada salinan terpisah. Simpan bukti lokal dan laporkan hasilnya kepada Bos.
- [Checklist 20 sesi dan pemutusan USB](https://github.com/garulangit/tejo-idstudio/blob/v2.4-production/v2/docs/03-Kamera.md) masih harus dijalankan pada perangkat fisik. Gunakan data uji sebelum sesi produksi. Periksa detail wajah, dimensi JPEG, ambil ulang, cocokkan NIK, cek pemulihan setelah USB terputus dan pastikan tidak ada foto lintas sesi.
- Untuk JPEG yang sudah ada, pilih Foto Manual. Pemantauan folder EOS Utility tetap tersedia secara terpisah. Gunakan folder lokal khusus di luar proyek, pilih kru, lalu **Pantau folder EOS** sebelum menjepret. File awal diabaikan. Tunggu transfer stabil dan periksa identitas sebelum menyetujui setiap file.

## Pengembangan

Gunakan Node 24, Python 3.12 x64 dan npm dari v2. Buat .venv dan aktifkan, jalankan npm ci, npm run setup, python -B tools/check_kit.py, npm run lint, npm test, npm run build. Gunakan npm run test:live untuk pengukuran Live View, npm run test:export untuk dialog ZIP atau npm run test:ui untuk seluruh alur dengan CHROMIUM menunjuk ke Chrome atau Chromium lokal untuk uji antarmuka. Pada desktop yang mendukung Electron jalankan npm start atau npm run e2e. Tanpa GUI, jalankan python studio.py dengan pesan JSON Lines dari main.cjs. Untuk beban sintetis buat sample/Batch sesuai [matriks](https://github.com/garulangit/tejo-idstudio/blob/v2.4-production/v2/docs/05-Penerimaan.md), jalankan npm run soak lalu python mixed.py.

Di Windows gunakan PowerShell 7, VS 2022 Desktop C++, Windows SDK dan CMake. Jalankan `pwsh -File ./build.ps1` dari v2. Hasil ada di release. Build menyertakan bridge x64 dengan pemuatan dinamis EDSDK serta WPD. Untuk pengujian lokal dengan lisensi yang mengizinkan, atur CANON_SDK_ZIP ke ZIP resmi atau CANON_RUNTIME ke folder EDSDK_64/Dll lalu jalankan `pwsh -File ./build.ps1 -Canon`. Jangan membagikan hasil berisi SDK tanpa otorisasi. Build CI tidak menerima opsi tersebut.

Distribusi dibatasi untuk evaluasi internal. Tinjau lisensi PyMuPDF (AGPL atau komersial), Electron, pustaka lain, PDF, lisensi OFL yang disertakan dan hak font lokal sebelum distribusi. Tidak ada klaim PDF/X atau seluruh warna CMYK.

Jalankan `python render_soak.py` setelah membuat sample/Batch untuk merender 600 pasang desain simulasi dan memeriksa semua checksum. Hasil JSON memuat durasi, jumlah per status, penggunaan disk dan memori puncak dalam byte. Uji ini tidak memerlukan R50 atau Impact.
