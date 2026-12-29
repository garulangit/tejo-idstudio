# Tejo Card Studio 2.1.0

Panduan operator · Windows x64 · Kandidat evaluasi internal

## Instalasi

Buka [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml), pilih run hijau pada revisi 2.1 yang diuji lalu Artifacts → Tejo-Card-Studio-v2.1-win-x64-portable. Ekstrak unduhan. Bandingkan nilai berikut dengan SHA256SUMS.txt sebelum mengekstrak paket.

```powershell
Get-FileHash .\Tejo-Card-Studio-v2.1-win-x64-portable.zip -Algorithm SHA256
```

Ekstrak ZIP bagian dalam seluruhnya ke folder lokal. Jalankan **Tejo Card Studio.exe** dari folder lengkap. Jangan memindahkan EXE sendirian. Paket CI tanpa tanda tangan digital, tanpa EDSDK dan tanpa Impact. Jika Windows memblokirnya, minta TI memeriksa asal, hash dan kebijakan aplikasi. Pertahankan proteksi Windows.

## Sesi pertama

1. **Proyek**. Lanjutkan proyek terakhir atau buka folder TJ-… yang lengkap. Uji versi baru dengan salinan atau pulihkan cadangan ke folder baru. Untuk proyek baru ketik nama dan pilih folder lokal yang bisa ditulis di luar aplikasi. Aktifkan **Mode latihan** hanya untuk simulasi. Ekspor percetakan dikunci selama latihan.
2. **Data Kru**. Unduh Master-Karyawan. Pilih XLSX dan gunakan kolom NIK bertipe teks agar `000001` tetap utuh. Impor master, periksa baris lalu **Proses semua valid**. Atau pilih **Tambah kru** dan isi NIK, nama, jabatan serta operator. Pilih **Sunting** untuk memperbarui data pada NIK yang sama. Contoh sintetis tersedia di [sample](https://github.com/garulangit/tejo-idstudio/tree/v2.1-ui-ux/v2/sample).
3. **Foto**. Pilih Kamera R50, Foto Manual atau Photo Merge. Untuk sesi perseorangan, cari NIK utuh lalu tekan Enter. Jika nama sama, pilih NIK dari tabel. Memilih kru di Foto mencatat kehadiran sekali meski sesi dibatalkan. Gunakan **Tinjau** untuk memeriksa hasil tanpa mencatat kehadiran baru.
4. Untuk kamera, tekan Enter pada tombol sambungkan lalu tunggu gambar. Tekan **Spasi** saat bidang foto terfokus. Untuk manual, pilih JPEG atau PNG. Periksa foto, nama, NIK, ID Card dan ID Board. Di layar sempit buka **Kontrol** untuk zoom, geser, putar atau pulihkan foto dan crop revisi terdahulu. Periksa kedua desain kembali.
5. Saat bidang foto terfokus, panah kiri/kanan memilih kandidat dan Spasi memotret ulang jika kamera siap. **Enter** atau **Simpan & lanjut** menyetujui pratinjau aktif. Tunggu pesan tersimpan. Fokus kembali ke pencarian. **Esc** menutup kontrol atau meminta pembatalan sesi. Foto yang belum terikat akan tersedia di **Tinjau** untuk dicocokkan manual.
6. **Produksi**. Tunggu status siap cetak. Jika Board tertahan, pasang Impact reguler berlisensi yang mengizinkan embedding. Buka ulang aplikasi lalu klik **Coba lagi**. Untuk hasil di bawah 300 ppi gunakan foto beresolusi lebih tinggi atau kurangi zoom. Foto disetujui bisa masih mengantre render.
7. Pilih **Semua siap**, **Revisi berubah** atau **Terpilih** lalu centang NIK untuk subset. Klik **Buat ZIP percetakan**, periksa jumlah yang akan dikirim dan yang dilewatkan. Tunggu sampai nama ZIP tampil. Kirim hanya ZIP vendor setelah memeriksa hasil. JSON terpisah berisi urutan NIK dan revisi internal. Uji cetak 100%, orientasi dupleks, kontras dan QR pada mesin tujuan.

## Batch Photo Merge

Gunakan format Photo-Merge di **Foto → Photo Merge** untuk memasangkan daftar dan folder sekaligus, tanpa mencatat presensi. Contoh latihan memakai `Merge-3.csv` dan folder `sample`. Isi kolom PhotoPath dengan jalur di dalam folder pilihan atau kosongkan agar nama berkas dicocokkan persis dengan NIK. Periksa thumbnail dan NIK sebelum memilih **Proses semua valid**. Unduh koreksi untuk baris gagal. Jeda berlaku setelah kelompok berjalan. Lanjutkan atau buka kembali daftar dan folder yang sama setelah menutup aplikasi. Impor ulang identik tidak menambah revisi.

## Cadangan dan pemulihan

Di **Cadangan dan Pemulihan** pilih **Cadangkan sekarang** ke drive lokal lain. Setiap cadangan memakai direktori baru. Simpan beberapa generasi terpisah. Tutup aplikasi, buka lagi, pilih Pulihkan cadangan, pilih folder Cadangan-… lalu folder induk tujuan baru. Periksa jumlah, foto dan antrean render. Jangan menyalin SQLite saja saat aplikasi aktif. Setelah gangguan, buka proyek yang sama. Periksa foto tanpa persetujuan di kotak masuk dan ulangi pekerjaan gagal. Jangan mengirim file .part. Lokasi EOS harus dipilih lagi tiap membuka aplikasi.

## Canon EOS R50

Paket Windows memuat `resources/worker/canon/bridge.exe`. Anda dapat mencoba USB langsung tanpa EOS Utility dan tanpa SDK. Jalur Windows memakai perintah PTP Canon melalui Windows Portable Devices (WPD). Dukungan perintah tersebut bergantung pada driver dan firmware. Belum ada pengujian dengan R50 fisik.

### Langkah pertama tanpa SDK

1. Jika tombol bertuliskan **Sambungkan simulator**, selesaikan sesi latihan. Di Proyek pilih **Buat proyek kamera asli**, konfirmasi penyalinan dan pilih folder di luar proyek lama. Data master kru dan NIK disalin ke proyek terpisah. Foto, presensi dan hasil uji tetap di proyek lama. Untuk proyek baru, biarkan kotak latihan kosong.
2. Tutup EOS Utility termasuk launcher di tray, aplikasi webcam, Photos dan aplikasi lain yang memakai kamera. EOS Utility tidak perlu diinstal. Pakai satu EOS R50 standar, baterai cukup, lensa dan kartu memori siap. Mode foto P, satu jepretan, kualitas JPEG Large saja. Matikan koneksi nirkabel yang menghalangi USB.
3. Atur aplikasi koneksi USB kamera ke impor foto/kendali jarak jauh, keluar dari menu, lalu hubungkan kabel USB-C **data** langsung ke laptop. Hindari mode webcam dan hub. Pastikan kamera muncul di Device Manager → Portable Devices. Tidak perlu mengganti driver.
4. Di Foto → Kamera R50, sebelum memilih kru, pilih **USB Windows · tanpa SDK** dan klik **Uji Live View**. Tes menampilkan gambar pertama dan menutup koneksi. Tes ini tidak menjepret, menyimpan foto atau mencatat presensi.
5. Pilih kru atau cari NIK dan tekan Enter. Pastikan nama benar. Klik **Sambungkan EOS R50** dan tunggu gambar bergerak. Atur fokus pada subjek lalu klik **Jepret · Spasi**. Untuk fokus manual, siapkan fokus lensa dan matikan Autofokus. Jangan menekan shutter kamera bersamaan.
6. Tunggu unduhan JPEG resolusi penuh, periksa kedua desain dan NIK, lalu simpan. Bila perlu, ambil ulang sebelum menyimpan. Kamera diarahkan ke penyimpanan komputer selama sesi. Jangan mengandalkan salinan pada kartu. Akhiri sesi sebelum mencabut USB.

Jika **NO_DEVICE**, periksa kabel, mode USB dan daya. Filter USB khusus Canon 04A9:330D (EOS R50, tidak mencakup R50 V). Jika **BUSY**, tutup aplikasi lain dan menu kamera. Jika **EVF_TIMEOUT** atau **TIMEOUT**, tunggu transfer berhenti lalu sambungkan ulang. Jika **WPD**, **USB_PROPERTIES**, **USB_COMMAND** atau **UNSUPPORTED** tetap muncul, catat kodenya dan versi Windows serta firmware. Jalur USB tersebut bisa terhalang driver. Pilih EDSDK resmi jika tersedia. Aplikasi tidak mengganti koneksi yang gagal dengan gambar simulasi.

### Canon EDSDK opsional

Gunakan [portal pengembang Canon](https://developercommunity.usa.canon.com/) atau hubungi Canon di wilayah Anda untuk memperoleh EDSDK Windows x64 seri 13 yang mendukung EOS R50. Ikuti ketentuan lisensi Canon. DLL tidak disertakan di ZIP. Di **Pengaturan → Buka folder runtime Canon**, letakkan `EDSDK.dll` dan `EdsImage.dll` dari `EDSDK_64/Dll` dalam satu paket resmi ke `resources/worker/canon/runtime/`. Buka kembali aplikasi, pilih **Canon EDSDK**, ulangi uji dan pemotretan. Tidak perlu kompilasi ulang atau EOS Utility. Jangan memakai DLL dari situs unduhan atau repositori contoh.

### Verifikasi lapangan dan mode manual

- [Checklist 20 sesi dan pemutusan USB](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/03-Kamera.md) masih harus dijalankan pada perangkat fisik. Gunakan data uji sebelum sesi produksi. Periksa detail wajah, dimensi JPEG, ambil ulang, cocokkan NIK, cek pemulihan setelah USB terputus dan pastikan tidak ada foto lintas sesi.
- Untuk JPEG yang sudah ada, pilih Foto Manual. Pemantauan folder EOS Utility tetap tersedia secara terpisah. Gunakan folder lokal khusus di luar proyek, pilih kru, lalu **Pantau folder EOS** sebelum menjepret. File awal diabaikan. Tunggu transfer stabil dan periksa identitas sebelum menyetujui setiap file.

## Pengembangan

Gunakan Node 24, Python 3.12 x64 dan npm dari v2. Buat .venv dan aktifkan, jalankan npm ci, npm run setup, python -B tools/check_kit.py, npm run lint, npm test, npm run build. Gunakan npm run test:ui dengan CHROMIUM menunjuk ke Chrome atau Chromium lokal untuk uji antarmuka. Pada desktop yang mendukung Electron jalankan npm start atau npm run e2e. Tanpa GUI, jalankan python studio.py dengan pesan JSON Lines dari main.cjs. Untuk beban sintetis buat sample/Batch sesuai [matriks](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/05-Penerimaan.md), jalankan npm run soak lalu python mixed.py.

Di Windows gunakan PowerShell 7, VS 2022 Desktop C++, Windows SDK dan CMake. Jalankan `pwsh -File ./build.ps1` dari v2. Hasil ada di release. Build menyertakan bridge x64 dengan pemuatan dinamis EDSDK serta WPD. Untuk pengujian lokal dengan lisensi yang mengizinkan, atur CANON_RUNTIME ke folder DLL resmi lalu jalankan `pwsh -File ./build.ps1 -Canon`. Jangan membagikan hasil berisi SDK tanpa otorisasi. Build CI tidak menerima opsi tersebut.

Distribusi dibatasi untuk evaluasi internal. Tinjau lisensi PyMuPDF (AGPL atau komersial), Electron, pustaka lain, PDF, lisensi OFL yang disertakan dan hak font lokal sebelum distribusi. Tidak ada klaim PDF/X atau seluruh warna CMYK.

Jalankan `python render_soak.py` setelah membuat sample/Batch untuk merender 600 pasang desain simulasi dan memeriksa semua checksum. Hasil JSON memuat durasi, jumlah per status, penggunaan disk dan memori puncak dalam byte. Uji ini tidak memerlukan R50 atau Impact.
