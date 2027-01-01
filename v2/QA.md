# Tejo Card Studio 2.6.0 · Kandidat internal

[Editor dan transfer template](docs/2.6/CATATAN-RILIS.md) · [Uji lapangan](docs/2.6/LAPANGAN.md) · [Identitas dan koreksi](docs/2.5/CATATAN-RILIS.md)

# Tejo Card Studio 2.5.0 · Pengujian internal

[Panduan koreksi dan migrasi](docs/2.5/CATATAN-RILIS.md) · [Uji lapangan](docs/2.5/LAPANGAN.md). Bukti versi terdahulu di bawah ini bersifat historis.

# Tejo Card Studio 2.4.0 · Verifikasi paket Windows x64

Kandidat evaluasi internal. Periksa SHA-256 ZIP bagian dalam terhadap SHA256SUMS.txt dari unduhan Actions yang sama. Cocokkan juga dengan anotasi job Windows. Lihat QA.txt untuk hasil smoke paket tersebut dan icon.png untuk ikon EXE yang diekstrak.

[Regresi tema 2.1](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/TEMA.md) · [SDK Canon](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/SDK.md) · [Kompatibilitas kamera](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/KAMERA.md) · [Pembanding awal 48 tangkapan layar](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/QA.md) · [Desain dan asal logo](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/DESIGN.md) · [Riwayat QA 2.0](https://github.com/garulangit/tejo-idstudio/blob/992a6c1/v2/QA.md)

## Evaluasi 2.4

[Catatan rilis dan 8 tangkapan layar](docs/2.4/CATATAN-RILIS.md) · [11 skenario lapangan dan tabel 10 NIK](docs/2.4/LAPANGAN.md)

Basis `047fd95d4e69706950154ecfde40b64642eead78`. Gunakan hasil [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml) pada SHA yang sesuai dengan paket. Hash ZIP aplikasi dapat berbeda antarbuild.

| Pemeriksaan | Bukti yang diperiksa |
|---|---|
| Worker dan kit | Lokal 46/46 tes Python, 1/1 tes Node, 40/40 hash kit, PTP sintetis, lint dan Angular lulus. |
| 10 sesi beruntun | JPEG direkam dari simulator sebelum disimpan. Sepuluh NIK, hash asli dan pasangannya di sesi serta revisi diperiksa. Sepuluh job selesai. Setelah buka ulang, periksa integritas dan bandingkan 20 PDF terhadap render acuan dari pasangan masukan pada 90 dpi. |
| Putus dan gagal transfer | Playwright menggunakan transport sintetis. Periksa sambung ulang yang berhasil lalu gangguan berlanjut hingga tiga percobaan. Periksa satu perintah per kegagalan dan tidak ada jepret ulang. Worker diuji terpisah untuk DISCONNECTED, TIMEOUT dan CARD. |
| Baterai dan kartu | Tampilan nilai 5% dan pesan kartu dengan input sintetis. Pengukuran baterai fisik dan penolakan kamera saat kartu penuh masih NOT RUN. |
| Dupleks | Dua tes baru awalnya gagal karena grup transparansi CMYK hilang. Setelah koreksi, raster empat halaman dupleks serta dua halaman gabungan Card dan Board identik dengan acuan pada 300 dpi. Pemindaian QR dari kertas masih NOT RUN. |
| Skala | Playwright memeriksa ukuran viewport, rasio piksel aktual, dua tema, batas dan keterjangkauan kontrol. Windows menjalankan EXE pada skala 1, 1,25 dan 1,5. Pemeriksaan monitor oleh operator tetap terpisah. |
| Unduh ulang | Runner mengunduh artifact lewat ID unggahan. SHA-256 ZIP dicocokkan dengan paket awal dan SHA256SUMS.txt. Setelah ekstraksi periksa hash dokumen serta gambar, keberadaan EXE aplikasi, worker dan bridge, lalu jalankan EXE dengan `--smoke`. |

**NOT RUN untuk seluruh uji fisik L01–L11 versi ini.** Pengujian sintetis tidak menetapkan hasil lapangan. Bos masih perlu memutuskan izin adaptasi logo Trans Jogja dan penerimaan EXE unsigned atau kebutuhan signing.

### Mengulang verifikasi

Dari v2 dengan lingkungan pengembangan aktif, jalankan `python -B tools/check_kit.py`, `npm run lint`, `npm run build`, `npm test`, `node --test tools/ui/recent.test.cjs` dan `npm run test:ui`. Atur CHROMIUM ke Chrome lokal dan TEJO_SHOTS ke folder sementara agar screenshot tersimpan. Untuk isolasi gunakan `python -m unittest -v test_field` atau `python -m unittest test_export`. Build Windows mengikuti README. Simpan bukti pengujian perangkat secara lokal.

## Riwayat Live View 2.3

[Metode, bukti fps dan panel diagnostik](https://github.com/garulangit/tejo-idstudio/blob/v2.3-liveview/v2/docs/2.3/LIVEVIEW.md)

- Dari main `30d4b36c48dab7645198f52d2fcf18da3a323400`. Transport JPEG terkontrol di Chromium lokal, 1366 × 768, naik dari 9,11 ke 30,50 fps. Simulator melalui worker hingga gambar selesai dimuat mencapai 27,79 fps. Ambang sintetis 20 fps.
- Job Windows menguji EVF 720 × 960 tanpa kompresi ulang dan 1600 × 1200 menjadi 960 × 720. Tes membandingkan byte JPEG hasil jepret 2400 × 3200 terhadap sumber sintetis. Periksa angka, status dan checksum di Actions pada SHA yang sama dengan paket.
- NOT RUN untuk uji fisik 2.3. Pertahankan resolusi kamera semula. PR #5 telah digabung ke main. Kelancaran fisik pada 2.4 tetap perlu dinilai ulang.

## Ekspor 2.2

[Hasil pengukuran, daftar isi ZIP dan tangkapan layar](https://github.com/garulangit/tejo-idstudio/blob/v2.2-export-checklist/v2/docs/2.2/EKSPOR.md)

- Dari main `971407913f7e779e3a0fc748785b7f35184777bc`. PASS lokal untuk kit, lint, build Angular, preferensi proyek, 38 tes Python dan matriks 4.095 kombinasi susunan berkas. Uji pembuatan ZIP mencakup 18 kasus. Untuk foto sintetis 000001, ZIP awal 17.466.531 byte turun menjadi 881.302 byte. PDF cocok dengan hasil render.
- Uji alur operator dan paket Windows per revisi ada di [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml). Gunakan SHA256SUMS.txt dari unduhan yang sama. Ukuran paket aplikasi berbeda dari ukuran ZIP pesanan percetakan.
- Tidak ada perubahan pada kode kamera, renderer atau kit. Rancangan pemilik mencatat uji R50 pada 2.1 lulus 30 Desember 2026. Kamera dan cetak fisik tidak diuji ulang pada fase ekspor ini.

## Riwayat 2.1

- Basis main `18775a7cbb51e180617e401069b14ebd06076ec0`. Kit, build Angular, 29 tes Python, preferensi proyek lama, Playwright 12 kombinasi viewport dan skala dan pemulihan proyek sintetis lulus. Render 600 pasang simulasi dan checksum lulus. Uji produksi 600 orang dengan foto asli belum dilakukan.
- [Build d216beb](https://github.com/garulangit/tejo-idstudio/actions/runs/52507507392) lulus pengujian Windows Server 2022, ikon, metadata, ekstraksi, tema gelap dan terang pada faktor skala Electron 1, 1,25 dan 1,5, simulator, render, buka ulang, unduh ulang dari Actions dan uji EXE kembali. Hash berubah antarbuild. Gunakan SHA256SUMS.txt dari unduhan yang sama.
- USB probe tanpa perangkat menghasilkan NO_DEVICE. Transport PTP sintetis serta ABI, penolakan DLL asing, pemulihan BUSY, ISO, AF, EVF, JPEG, ambil ulang dan pemulihan setelan dengan DLL sintetis diuji terpisah. Paket standar menyertakan bridge, tanpa SDK Canon, DLL uji atau Impact. Aplikasi belum ditandatangani. Logo bersifat sementara sampai izin merek dikonfirmasi.

## Sebelum layanan nyata

1. Uji laptop Windows bersih secara offline, skala 100%, 125% dan 150%, keyboard, pembaca layar, pemilih berkas, resize dan penutupan saat transfer. Pakai cadangan terpisah dan data sintetis. Periksa folder hasil, presensi dan NIK setelah memulihkan.
2. Uji EOS R50, kabel USB, driver WPD, EOS Utility secara terpisah dan EDSDK resmi bila tersedia. Ikuti [20 sesi dan pemulihan](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/03-Kamera.md). Impor ZIP resmi 13.20.10 sudah diperiksa lokal. Pemuatan DLL resmi di Windows dan sesi perangkat fisik belum diuji.
3. Verifikasi Impact reguler berlisensi, kualitas wajah, ukuran, cetak bolak-balik dan QR pada mesin tujuan. Setujui hasil fisik sebelum batch produksi. Batasi akses ke folder proyek dan cadangan karena aplikasi tidak mengenkripsi data sendiri.

## Audit 2.5
- Basis 2bf82e1a0f0b8ee5ed6204c1dc2c77d3a3d59616. Jalankan tools/legacy_fixture.py dengan PYTHONPATH menunjuk arsip v2 basis, lalu PYTHONPATH=. python tools/verify_legacy.py pada direktori acuan yang sama. Manifest di luar proyek. Dua jalur lokal lulus, masing-masing 12 UID unik, 11 hash termasuk retake, 10 foto, 2 kosong, 20 PDF simulasi, swap, restart dan restore. Uji lock, WAL, aset hilang, kegagalan salin dan publikasi memakai salinan sementara.
- Risiko tinggi. Revisi koreksi pertama memakai ID dengan tanda hubung yang ditolak jalur render. Diperbaiki di 2fe5486. Uji nama folder dan render ulang pada kedua jalur lulus.
- KIT.sha256 mengunci MULAI.md dan .gitignore. Keduanya dipulihkan di 2fe5486. Panduan baru terpisah di docs/2.5. KIT asli dipertahankan.
- Audit IPC menemukan daftar perintah preload desktop belum mengikuti ops.json. Pemeriksaan smoke sekarang membandingkan API desktop dan menguji unduh/baca Excel dengan worker paket.
- Skenario Chromium dengan worker lokal mencakup penolakan konflik, validasi, penerapan dan undo dari UI. Bukti terang dan gelap di docs/2.5. Tidak ada penilaian DPI Windows fisik.

## Verifikasi 2.6
- Pengujian editor Chromium dengan worker asli pada viewport logis 1366×768, 1093×614, 1920×1080 dan 911×512. Dua tema. Seret, undo, nilai angka, simpan dan penerapan. Inspeksi menemukan benturan UUID Board dengan kontak di bawah. Pindahkan ke atas strip dan gunakan alas putih. Uji ulang dengan pembesaran.
- Uji JPEG menemukan atribut jumlah frame tidak selalu tersedia. Pembaca memperlakukan format gambar tunggal tanpa atribut itu sebagai satu frame. Tes impor JPG/PNG, PDF berotasi, transfer mandiri, paket berbahaya, glyph, versi dan pemulihan terdapat dalam test_layout.py.
- Sumber sintetis 2.4 langsung ke 2.6 serta melalui salinan 2.5. Sampel 10 kru difoto, satu retake dan 2 kru kosong. Verifikasi terpisah UUID penuh pada 20 PDF simulasi. Cetak fisik, DPI nyata, kamera dan proyek Bos tetap NOT RUN.

## Auto Center · verifikasi tambahan

- Jalankan `python -m unittest test_ai test_ai_template` di 2.6, atau `python -m unittest test_ai` di 2.5. Gunakan `CHROMIUM=/usr/bin/chromium WIDTH_TEST=1366,1093,911 node tools/ui/run.cjs --ai` setelah build. Semua contoh memakai kru sintetis dan aset publik. Informasi lisensi tersedia di ai/SUMBER.md.
- Linux 3.12, 2.6. Suite penuh 66/66 dalam 196,867 detik. Suite AI terpisah 12/12 dalam 60,758 detik. Pengamatan pemanggilan framing.detect yang benar-benar selesai mencatat 17 inferensi, termasuk 0, 1 dan 2 wajah. Angka itu tidak mengukur akurasi populasi. Dua tes geometri memakai koordinat. Tes lain memeriksa EXIF, fallback, konflik, kepemilikan, kegagalan transaksi, kamera, impor, revisi dan template. 60 permintaan frame pada uji isolasi tidak memanggil detektor. Satu permintaan jepret memanggil kamera sekali.
- Playwright dengan worker nyata pada 1366×768, 1093×614 dan 911×512 lulus dua tema dalam 145,6 detik. Periksa dokumen dan screenshot di docs/2.6. Coba empat foto, batalkan analisis, analisis ulang, periksa dua kegagalan, bandingkan empat tampilan, terapkan lalu urungkan satu. Di 2.5 tes AI 11/11 dalam 64,619 detik dan UI dua tema 1366×768 lulus.
- Temuan risiko tinggi pada zoom. ImageOps.fit menerima ukuran keluaran sehingga zoom lama dapat sekadar mengurangi piksel. Pertahankan format empat nilai dan hasil raster sebelumnya. Uji kesamaan byte dengan ImageOps.fit. Gunakan jendela eksplisit untuk zoom baru. Risiko tinggi lainnya adalah usulan lama ikut diterapkan setelah perubahan. Periksa UUID, revisi aktif, token usulan dan SHA sumber. Uji perubahan urutan, token lama, foto rusak dan rollback pada kru kedua.
- Pemeriksaan tampilan menemukan kartu terlalu tinggi di panel perbandingan. Ukuran gambar kini mengikuti ruang layar dengan scroll untuk tampilan kecil. Periksa dua desain dan kedua tema. Tes Windows menggunakan --smoke dengan inferensi asli, perbandingan checksum setelah unduh, dan pemblokiran koneksi keluar proses yang diekstrak. Kamera fisik, PC pengguna dan hasil cetak tetap menunggu Bos.

### PR #7 · Regresi Auto Center dan privasi

Jalankan `python -m unittest test_ai` dan sesudah build jalankan `WIDTH_TEST=1366,911 node tools/ui/run.cjs --ai`. Skenario meliputi usulan berulang, batch campuran, fitur nonaktif, Undo, disk penuh, manifest, pemulihan dan checksum. Di runner Windows sekali pakai, langkah check_backup_acl.ps1 memakai akun uji lokal sementara tanpa hak administrator. File kontrol di induk harus terbaca dan 9 berkas privat harus ditolak. Akun dihapus setelah uji. Pemeriksaan ini tidak menguji ACL laptop operator atau mengubah cadangan lama.
