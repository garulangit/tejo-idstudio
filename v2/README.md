# TJ ID Studio 2.0 • kandidat pengujian internal

## Instalasi Windows x64

Buka [Actions TJ ID Studio v2](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml), pilih run hijau pada v2-rebuild, lalu Artifacts → TJ-ID-Studio-v2-win-x64-portable. Ekstrak unduhan. Periksa SHA256SUMS.txt dengan PowerShell.

```powershell
Get-FileHash .\TJ-ID-Studio-v2-win-x64-portable.zip
```

Ekstrak ZIP bagian dalam seluruhnya ke folder lokal. Jalankan **TJ ID Studio.exe** dari folder lengkap. Jangan memindahkan EXE sendirian. Paket CI tanpa tanda tangan digital, tanpa EDSDK dan tanpa Impact. Jika Windows memblokirnya, minta TI memeriksa asal, hash dan kebijakan aplikasi. Pertahankan proteksi Windows.

## Uji pertama dan alur operator

1. Unduh format Master-Karyawan atau Photo-Merge dari halaman awal. Format CSV UTF-8 dan XLSX tersedia secara lokal. Pilih XLSX untuk menjaga nol awal NIK. Contoh sintetis ada di folder sample pada cabang yang sama.
2. Beri nama proyek, centang simulasi jika ingin mencoba Live View tanpa Canon. Pilih folder lokal yang bisa ditulis di luar aplikasi. Simpan folder TJ-… secara utuh dan lindungi dengan izin pengguna Windows. Simulasi tidak dapat diekspor.
3. Muat data kru dengan Dummy_600_Karyawan.xlsx. Periksa 600 baris dan klik Proses semua valid. Atau tambah satu kru. Lihat [kontrak kolom](docs/02-Operasi.md). Nilai Operator wajib diisi. Untuk konflik, perbaiki daftar dan impor ulang. Ubah data cetak melalui Kru → Sunting dengan NIK yang sama.
4. Di Manual cari 000001 dan tekan Enter. Pilih sample/Photos/000001.jpg. Cocokkan nama, NIK dan kedua desain. Gunakan kontrol per desain, lalu lepaskan fokus kolom sebelum memakai pintasan. Panah memilih kandidat. Enter menyimpan versi yang sedang ditinjau. Tunggu tanda tersimpan sebelum menutup aplikasi. Lanjutkan proyek terakhir atau buka folder TJ-… untuk melanjutkan.
5. Untuk Photo Merge pilih Import → Pilih daftar dan folder foto, pilih Merge-3.csv dan folder sample. Path eksplisit harus berada di bawah folder pilihan. Jika kosong, satu nama file harus sama dengan NIK. Periksa thumbnail dan unduh daftar koreksi. Jeda berlaku setelah kelompok berjalan. Setelah menutup aplikasi, pilih kembali daftar yang sama untuk melanjutkan. Impor ulang identik tidak menambah revisi atau presensi.
6. Di Produksi tunggu status siap cetak. Impact reguler lokal yang mengizinkan embedding diperlukan untuk Board. Jika tidak ada, depan tetap dirender. Setelah memasang font berlisensi buka ulang dan klik Coba lagi. Gunakan foto beresolusi lebih tinggi atau kurangi zoom untuk hasil di bawah 300 ppi.
7. Pilih semua, revisi berubah, atau kru terpilih. Periksa jumlah sebelum menyetujui paket. Tunggu sampai nama ZIP tampil. Kirim hanya ZIP vendor setelah memeriksa hasil. JSON di sebelahnya berisi urutan NIK dan revisi internal. Uji cetak 100%, orientasi duplex, kontras dan QR pada mesin tujuan.

## Cadangan dan pemulihan

Pada Pengaturan pilih Cadangkan sekarang ke drive lokal lain. Setiap cadangan memakai direktori baru. Simpan beberapa generasi terpisah. Tutup aplikasi, buka lagi, pilih Pulihkan cadangan, pilih folder Cadangan-… lalu folder induk tujuan baru. Periksa jumlah, foto dan antrean render. Jangan menyalin SQLite saja saat aplikasi aktif. Setelah gangguan, buka proyek yang sama. Periksa foto tanpa persetujuan di kotak masuk dan ulangi pekerjaan gagal. Jangan mengirim file .part. Lokasi EOS harus dipilih lagi tiap membuka aplikasi.

## Canon EOS R50

Paket Windows memuat `resources/worker/canon/bridge.exe`. Anda dapat mencoba USB langsung tanpa EOS Utility dan tanpa SDK. Jalur Windows memakai perintah PTP Canon melalui Windows Portable Devices (WPD). Dukungan perintah tersebut bergantung pada driver dan firmware. Belum ada pengujian dengan R50 fisik.

### Langkah pertama tanpa SDK

1. Jika tombol lama bertuliskan **Sambungkan simulator**, buka proyek latihan menggunakan ZIP baru. Di Studio pilih **Buat proyek kamera asli**, setujui penutupan sesi latihan dan pilih folder di luar proyek lama. Data master kru dan NIK disalin ke proyek terpisah. Foto, presensi dan hasil uji tetap di proyek lama. Untuk proyek baru, biarkan kotak latihan kosong.
2. Tutup EOS Utility termasuk launcher di tray, aplikasi webcam, Photos dan aplikasi lain yang memakai kamera. EOS Utility tidak perlu diinstal. Pakai satu EOS R50 standar, baterai cukup, lensa dan kartu memori siap. Mode foto P, satu jepretan, kualitas JPEG Large saja. Matikan koneksi nirkabel yang menghalangi USB.
3. Atur aplikasi koneksi USB kamera ke impor foto/kendali jarak jauh, keluar dari menu, lalu hubungkan kabel USB-C **data** langsung ke laptop. Hindari mode webcam dan hub. Pastikan kamera muncul di Device Manager → Portable Devices. Tidak perlu mengganti driver.
4. Di Studio → Live View, sebelum memilih kru, pilih **USB Windows · tanpa SDK** dan klik **Uji Live View**. Tes menampilkan gambar pertama dan menutup koneksi. Tes ini tidak menjepret, menyimpan foto atau mencatat presensi.
5. Pilih kru atau cari NIK dan tekan Enter. Pastikan nama benar. Klik **Sambungkan EOS R50** dan tunggu gambar bergerak. Atur fokus pada subjek lalu klik **Jepret · Spasi**. Untuk fokus manual, siapkan fokus lensa dan matikan Autofokus. Jangan menekan shutter kamera bersamaan.
6. Tunggu unduhan JPEG resolusi penuh, periksa kedua desain dan NIK, lalu simpan. Bila perlu, ambil ulang sebelum menyimpan. Kamera diarahkan ke penyimpanan komputer selama sesi. Jangan mengandalkan salinan pada kartu. Akhiri sesi sebelum mencabut USB.

Jika **NO_DEVICE**, periksa kabel, mode USB dan daya. Filter USB khusus Canon 04A9:330D (EOS R50, tidak mencakup R50 V). Jika **BUSY**, tutup aplikasi lain dan menu kamera. Jika **EVF_TIMEOUT** atau **TIMEOUT**, tunggu transfer berhenti lalu sambungkan ulang. Jika **WPD**, **USB_PROPERTIES**, **USB_COMMAND** atau **UNSUPPORTED** tetap muncul, catat kodenya dan versi Windows serta firmware. Jalur USB tersebut bisa terhalang driver. Pilih EDSDK resmi jika tersedia. Aplikasi tidak mengganti koneksi yang gagal dengan gambar simulasi.

### Canon EDSDK opsional

Gunakan [portal pengembang Canon](https://developercommunity.usa.canon.com/) atau hubungi Canon di wilayah Anda untuk memperoleh EDSDK Windows x64 seri 13 yang mendukung EOS R50. Ikuti ketentuan lisensi Canon. DLL tidak disertakan di ZIP. Di **Pengaturan → Buka folder runtime Canon**, letakkan `EDSDK.dll` dan `EdsImage.dll` dari `EDSDK_64/Dll` dalam satu paket resmi ke `resources/worker/canon/runtime/`. Buka kembali aplikasi, pilih **Canon EDSDK**, ulangi uji dan pemotretan. Tidak perlu kompilasi ulang atau EOS Utility. Jangan memakai DLL dari situs unduhan atau repositori contoh.

### Verifikasi lapangan dan mode manual

- [Checklist 20 sesi dan pemutusan USB](docs/03-Kamera.md) masih harus dijalankan pada perangkat fisik. Gunakan data uji sebelum sesi produksi. Periksa detail wajah, dimensi JPEG, ambil ulang, cocokkan NIK, cek pemulihan setelah USB terputus dan pastikan tidak ada foto lintas sesi.
- Untuk JPEG yang sudah ada, pilih Manual. Pemantauan folder EOS Utility tetap tersedia secara terpisah. Gunakan folder lokal khusus di luar proyek, pilih kru, lalu **Pantau folder EOS** sebelum menjepret. File awal diabaikan. Tunggu transfer stabil dan periksa identitas sebelum menyetujui setiap file.

## Pengembangan

Gunakan Node 24, Python 3.12 x64 dan npm dari v2. Buat .venv dan aktifkan, jalankan npm ci, npm run setup, python -B tools/check_kit.py, npm run lint, npm test, npm run build. Pada desktop yang mendukung Electron jalankan npm start atau npm run e2e. Tanpa GUI, jalankan python studio.py dengan pesan JSON Lines dari main.cjs. Untuk beban sintetis buat sample/Batch sesuai [matriks](docs/05-Penerimaan.md), jalankan npm run soak lalu python mixed.py.

Di Windows gunakan PowerShell 7, VS 2022 Desktop C++, Windows SDK dan CMake. Jalankan `pwsh -File ./build.ps1` dari v2. Hasil ada di release. Build menyertakan bridge x64 dengan pemuatan dinamis EDSDK serta WPD. Untuk pengujian lokal dengan lisensi yang mengizinkan, atur CANON_RUNTIME ke folder DLL resmi lalu jalankan `pwsh -File ./build.ps1 -Canon`. Jangan membagikan hasil berisi SDK tanpa otorisasi. Build CI tidak menerima opsi tersebut.

Distribusi dibatasi untuk evaluasi internal. Tinjau lisensi PyMuPDF (AGPL atau komersial), Electron, pustaka lain, PDF, lisensi OFL yang disertakan dan hak font lokal sebelum distribusi. Tidak ada klaim PDF/X atau seluruh warna CMYK.

Jalankan `python render_soak.py` setelah membuat sample/Batch untuk merender 600 pasang desain simulasi dan memeriksa semua checksum. Hasil JSON memuat durasi, jumlah per status, penggunaan disk dan memori puncak dalam byte. Uji ini tidak memerlukan R50 atau Impact.
