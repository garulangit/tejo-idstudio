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

- Gunakan baterai terisi, kabel USB data, JPEG resolusi penuh, dan nonaktifkan koneksi nirkabel yang menghalangi USB. Uji fokus dan eksposur. Siapkan folder masuk lokal khusus di luar proyek.
- **Paket standar**. Konfigurasi EOS Utility untuk mengirim JPEG ke folder tersebut. Pilih kru, lalu Manual → Pantau folder EOS sebelum menjepret. Berkas awal diabaikan. Tekan shutter di kamera atau EOS Utility. Tunggu transfer stabil lalu klik Periksa. Semua file perlu pengecekan identitas karena folder tanpa ID sesi. File terlambat tidak pernah disetujui otomatis.
- **Paket TI dengan bridge**. Tutup EOS Utility dan aplikasi lain yang mengunci kamera. Hubungkan tepat satu kamera, pilih kru lalu Live View → Sambungkan. Posisikan subjek, gunakan Spasi atau Jepret. Tunggu JPEG, periksa kedua desain dan simpan. Jika timeout pastikan JPEG aktif. Cabut dan sambungkan kembali bila sesi bermasalah. Pastikan transfer lama selesai sebelum mencoba lagi. Jangan menekan shutter fisik bersamaan dengan pemicu aplikasi. Jika gagal gunakan Manual.
- [Checklist 20 sesi dan pemutusan USB](docs/03-Kamera.md) masih harus dilaksanakan secara fisik.

## Pengembangan

Gunakan Node 24, Python 3.12 x64 dan npm dari v2. Buat .venv dan aktifkan, jalankan npm ci, npm run setup, python -B tools/check_kit.py, npm run lint, npm test, npm run build. Pada desktop yang mendukung Electron jalankan npm start atau npm run e2e. Tanpa GUI, jalankan python studio.py dengan pesan JSON Lines dari main.cjs. Untuk beban sintetis buat sample/Batch sesuai [matriks](docs/05-Penerimaan.md), jalankan npm run soak lalu python mixed.py.

Di Windows gunakan PowerShell 7 dan jalankan `pwsh -File ./build.ps1` dari v2. Hasil ada di release. Untuk TI yang memegang lisensi Canon, gunakan VS 2022 Desktop C++, Windows SDK, CMake dan EDSDK resmi x64. Atur CANON_EDSDK_ROOT ke folder induk Header dan Library/x64 atau EDSDK dan EDSDK_64. Atur CANON_RUNTIME ke folder DLL resmi yang cocok. Periksa versi SDK, kompatibilitas R50, lisensi redistribusi dan dependensi DLL sebelum menjalankan `pwsh -File ./build.ps1 -Canon` secara lokal. Jangan membagikan hasil berisi SDK tanpa otorisasi. Probe membaca stdin berupa pipe. Bridge belum diverifikasi terhadap SDK resmi.

Distribusi dibatasi untuk evaluasi internal. Tinjau lisensi PyMuPDF (AGPL atau komersial), Electron, pustaka lain, PDF, lisensi OFL yang disertakan dan hak font lokal sebelum distribusi. Tidak ada klaim PDF/X atau seluruh warna CMYK.

Jalankan `python render_soak.py` setelah membuat sample/Batch untuk merender 600 pasang desain simulasi dan memeriksa semua checksum. Hasil JSON memuat durasi, jumlah per status, penggunaan disk dan memori puncak dalam byte. Uji ini tidak memerlukan R50 atau Impact.
