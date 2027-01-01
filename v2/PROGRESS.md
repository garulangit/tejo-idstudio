# Tejo Card Studio 2.5.0 · Pengujian internal

[Panduan koreksi dan migrasi](docs/2.5/CATATAN-RILIS.md) · [Uji lapangan](docs/2.5/LAPANGAN.md). Bukti versi terdahulu di bawah ini bersifat historis.

# v2-rebuild
Basis work 77c44b7e6ef3cb9776e60c4c1d4a77c3c68945da. V1 memakai Vue, FastAPI, persetujuan dan rekonsiliasi SQLite. Aset dan aplikasi lama tetap terpisah.
Audit WindowsPhotobooth 7b38cf2 (native/edsdk-bridge, electron/main dan preload, camera.service dan package). Pola yang diambil adalah EVF persisten, proses kamera terpisah, perintah lewat preload dan JPEG dari transfer. Risiko utama adalah callback tanpa identitas setelah putus. Sesi baru harus memutus proses lama. Tidak mengambil kode atau binary referensi.

Kit PASS (python -B tools/check_kit.py). Alur Merge-3 dan pratinjau NIK 000001 PASS, 521/473 ppi. Worker penulis tunggal memiliki transaksi SQLite dan render. Pemantauan EOS memakai kotak masuk dengan konfirmasi manual bagi semua transfer.

Angular AOT PASS. Tests Linux v1 32 Python + 2 Vue PASS. V2 7 tests PASS, soak PASS 120 / 255 / 600 / 600 NIK dan hash cocok setelah impor ulang. Menunggu alur Windows.

Run 52474792802 Linux PASS, Windows FAIL. Chromium menemukan pustaka Angular belum ditautkan, ditambahkan linker sebelum bundle. Sumber C++ EDSDK lokal NOT RUN, tanpa SDK atau perangkat.

Run 52475212074 Windows FAIL WinError 32 lock.sqlite setelah percobaan koneksi kedua. Tutup koneksi yang gagal memperoleh kunci. Chromium PASS untuk tambah proyek, master CSV tiga kru, Manual 000001, dua desain dan Enter. Uji campuran tingkat layanan PASS 400 simulator, 150 impor, 50 berkas, 450 hadir. Tambahkan jurnal sesi, kandidat, impor dan hash artefak.

Run 52475502652 Linux PASS. Windows lolos tes, masuk electron-builder lalu FAIL. Tidak ada modul native Node di aplikasi. Nonaktifkan rebuild modul Node yang tak diperlukan, rangkum diagnostik build. Tes Linux tambahan termasuk penghentian proses sebelum dan sesudah commit PASS (15 total).

Run 52475891194 Linux PASS. PyInstaller dan Electron selesai, pemeriksaan isi Windows FAIL. Wheel Windows PyMuPDF menyertakan mupdf-devel/lib/mupdfcpp64.lib dan libmuthreads.lib. Ambil modul dan biner runtime saja, kecualikan mupdf-devel dan pertahankan audit. Ekspor menampilkan jumlah pasti, progres, pembatalan dan validasi akhir. Tes struktur dengan PDF kosong PASS.

89e2664 PASS run Windows dan Linux 52476309313, PR 52476319367. Pengunduhan ulang oleh proxy cloud ditolak, hash dari runner. Audit lanjut menemukan risiko mengubah data NIK lain lewat Sunting. NIK dikunci dan duplikat ditolak worker. Ditambahkan event folder, pemeriksaan transfer terlambat, indikator JPEG rusak, dan tes beban render. 18 tes Linux PASS, Angular Manual dan Live View sintetis PASS melalui Chromium. Lihat QA.md.

Run 52476936619 Windows FAIL test_late_eos. Tes memakai path pendek RUNNER~1 sementara watcher memakai path kanonis. Periksa keberadaan path hasil resolve sebelum simulasi waktu. Pemeriksaan sesi dan larangan atribusi otomatis tetap berlaku.

## Kamera asli dari 04d8301

WindowsPhotobooth 7b38cf2 memakai EVF persisten, transfer terpisah, dan proses EDSDK. Bridge baru dibangun juga pada Windows CI dengan pengikatan saat runtime, tanpa memasukkan DLL SDK. Tambahkan transport USB langsung PTP melalui WPD untuk R50 (VID 04a9, PID 330d). Referensi perilaku dan format wire Canon diperiksa di libgphoto2 303aa8e, camlibs/ptp2. Implementasi mandiri. Uji C++ Linux dengan transport sintetis PASS. Kamera USB fisik, SDK resmi dan validasi perangkat masih BLOCKED.

67785d4 berhasil dikompilasi di Windows. Tambahkan Uji Live View, pilihan USB atau EDSDK, jalur salin master proyek latihan tanpa foto atau presensi ke proyek kamera, serta panduan R50. PASS 22 tes Linux, lint, build UI, Chromium dan tes PTP sintetis. Uji kontrak DLL di Windows hanya menggunakan direktori sementara setelah paket diekstrak. Lihat anotasi workflow dan PR 2 untuk hasil tiap build. Belum ada pengujian R50 atau SDK resmi.

## 2.1 fase 1 · Audit alur operator dan rekam kondisi awal · dari 18775a7

Basis origin/main sama dengan tag 992a6c1 untuk v2. Kit termasuk seluruh SHA, lint, ngc/bundle, 22 unittest dan PTP C++ sintetis lulus. Chromium 4 viewport, 24 tangkapan sintetis. Playwright 1.66.1 dari frontend dipakai saat baseline. Lanjutkan identitas, alur, dan validasi Windows.

## 2.1 fase 2 · Identitas Tejo, proyek terakhir dan metadata portable · dari bbb4cb8

Pilih simbol lengkung dan lensa setelah inspeksi tiga sketsa. Tujuh ukuran ICO diverifikasi. Uji prioritas last.json dan sintaks main lulus. Periksa metadata dan smoke terkemas di CI, lalu lanjutkan integrasi UI.

## 2.1 fase 3 · Tinjau revisi tanpa presensi dan pulihkan kandidat · dari aeda116

Tiga regresi awal direproduksi lalu 25 tes lulus. Ruff lulus. Reimport 120, 255, 600, 600 dan campuran 400 simulator + 150 merge + 50 manual lulus. Render penuh berjalan. Lanjutkan UI dan uji lintas lapisan.

## 2.1 fase 4 · Lima tahap kerja, kamera, tinjauan dan produksi · dari a64fcba

Build, lint, 25 unittest, 7 integrasi (bagian dari 25) dan uji preferensi lulus. Perbaiki pemuatan ulang dua proof setelah rotasi satu desain. Playwright 1093×614 lulus termasuk pemulihan. Build perantara aeda116 lulus di Windows dan Linux. Perlu verifikasi semua viewport serta unduh ulang ZIP di CI.

## 2.1 fase 5 · Lindungi perpindahan proyek dan uji identitas ganda · dari d6d1759

Windows 2022 pada d6d1759 lulus build, ikon, bridge sintetis, unduh ulang, SHA dan smoke. Linux di Actions gagal di langkah gabungan, log unduhan terhalang. Pisahkan langkah dan laporkan galat Playwright. Tambah proyek kedua, fokus validasi dan perlindungan transfer. Regresi 1093×614 lulus setelah menunggu baris untuk setiap NIK tersimpan, termasuk dua nama sama, tinjauan, rotasi, manual, pemulihan, salin master dan utilitas. Ulangi Actions dan verifikasi gambar final.

## 2.1 fase 6 · Batasi presensi, periksa ekspor parsial dan rekam layar akhir · dari 5164f43

Pada 5164f43, Enter dari pencarian Data Kru memanggil select. Reproduksi gagal lalu lulus setelah membatasi pemilihan ke Foto dan Tinjau. Cek subset, pembatalan, pergantian revisi, kontras kontrol dan tampilan pendek. PASS lint, kit, build, 25 unittest, preferensi serta Playwright empat viewport, tambahan 980×500 untuk Simpan dan Kontrol. Panduan operator dan 24 layar sesudah. Windows Actions lulus pada 5164f43. Naikkan versi aksi download untuk Node 24. Lanjutkan laporan dan verifikasi PR.

## 2.1 fase 7 · Laporan QA, bukti perbandingan dan penerimaan lapangan · dari fbf25f9

fbf25f9 diuji di Chromium, 48 gambar sintetis dan 600 pasang render simulasi lokal lulus. Laporan mencatat waktu tugas, kontras, pengujian subset, batas DPI, simulator dan produksi. Build Windows antara 5164f43 lulus uji unduh ulang. Hash dan bukti build per PR dicatat di Actions serta deskripsi PR untuk menghindari perubahan hash setelah packaging. R50, SDK resmi dan cetak fisik masih perlu uji lapangan. Jangan merge tanpa persetujuan.

## 2.1 fase 8 · Verifikasi SDK Canon lokal dan kendali kamera · dari 086a2cc

Audit 247 entri SDK 13.20.10. Kedua DLL x64 tanpa Authenticode. Pengguna mengonfirmasi sumber portal Canon. SHA256 disematkan di bridge dan diverifikasi saat impor lokal. SDK tidak masuk Git. Tes impor ZIP asli lokal lulus. Lint dan 29 tes Python lulus. Uji ABI sintetis, BUSY, AF dan ISO menunggu Windows. Kemampuan perangkat fisik belum diuji. Lanjutkan UI, pengujian dan dokumentasi.

## 2.1 fase 8a · Isolasi definisi kompilasi DLL pengujian · dari 0373b0f

Pada 0373b0f bridge dan test_bridge terkompilasi. DLL uji gagal karena definisi sintetis tidak diteruskan ke target test_runtime. Isolasi target pengujian dengan TJ_SYNTHETIC_ONLY. Periksa ulang Windows di Actions.

## 2.1 fase 9 · Kamera Live, dua tema dan alur tanpa klik · dari 733bf3b

Build Windows 733bf3b lulus termasuk uji ABI sintetis dan penolakan DLL asing. Tema gelap bawaan dan terang tersimpan. Nama Kamera Live, sambungan otomatis, pemulihan pada jalur yang sama, panel ISO dan AF, pratinjau yang bisa diperbesar. Chromium 4 resolusi × 3 skala × 2 tema lulus lokal. Uji transport sintetis ulang lulus setelah menambahkan label ISO. Lanjutkan uji paket Windows dan laporan.

## 2.1 fase 10 · Buktikan skala Windows dan dokumentasikan impor SDK serta dua tema · dari d216beb

Pada d216beb Windows lulus EXE, tema, skala Electron 1/1,25/1,5, SHA256 dan ekstraksi ulang. Audit 26 simbol terhadap ekspor x64 dan pemeriksaan layout header lulus. Kit, lint, 29 tes, 7 integrasi dan 12 konfigurasi Chromium lulus. Dokumentasikan batas izin Canon, 26 tangkapan contoh dan laporan kompatibilitas. Paket standar tidak membawa SDK. Pemuatan runtime resmi, perangkat kamera dan cetak fisik NOT RUN. Build ulang dan checksum dicatat pada PR #3.

## 2.2 · Ekspor pilihan · dari main 971407913f7e779e3a0fc748785b7f35184777bc

Branch v2.2-export-checklist. Bawaan PDF depan dan Cetak.txt untuk satu NIK sintetis turun dari 17.466.531 menjadi 881.302 byte. Verifikasi kelengkapan, persetujuan parsial, identitas dan nama berkas. Tes awal mendeteksi pembuatan raster yang tidak diminta serta fokus hilang saat Esc. Keduanya sudah diperbaiki. PASS lokal kit, lint, build, preferensi proyek, 38 tes Python, 4.095 variasi jalur, 18 ZIP serta Playwright khusus ekspor pada 12 konfigurasi dan dua tema. Bukti di [EKSPOR.md](docs/2.2/EKSPOR.md).

Hasil regresi menyeluruh dan paket Windows beserta SHA-256 dicatat di Actions dan PR per revisi. Tanpa perubahan kamera, dependensi maupun artwork cetak. Uji kamera fisik dan cetak tidak dijalankan dalam fase ini. Tunggu audit dan persetujuan pemilik sebelum merge. Fase berikutnya memakai cabang baru dari main setelah 2.2 digabung.

### 2.2 · Perbaikan integritas dari 2856b38

Setelah tes lokal, penambahan panduan ekspor ke docs/04-Produksi.md mengubah salah satu berkas kit. Pemeriksaan arsip sumber serta [Actions](https://github.com/garulangit/tejo-idstudio/actions/runs/52797979696) mendeteksi perbedaan. Kembalikan dokumen kit persis dari 9714079 dan pindahkan panduan ke docs/2.2/EKSPOR.md. SHA-256 seluruh manifest dan tools/check_kit.py kembali PASS tanpa mengubah nilai acuan. Ulangi Actions dari revisi perbaikan.

### 2.2 · Fokus setelah Produksi dari ecee199

[PR Linux dan Windows](https://github.com/garulangit/tejo-idstudio/actions/runs/52798297415) lulus, termasuk ekspor satu NIK dengan Impact di Windows. Dalam [pengulangan terpisah](https://github.com/garulangit/tejo-idstudio/actions/runs/52798289351), Playwright terhenti di Tinjau. Reproduksi lokal setelah berpindah dari Produksi memperlihatkan fokus pencarian berpindah terlambat ke judul. Kini Tinjau mengarahkan fokus ke pencarian. Tes memeriksa fokus lalu mengetik NIK dengan keyboard. Reproduksi dan seluruh alur 1093 × 614 termasuk kedua dialog ekspor kembali lulus. Gabungkan baris galat Playwright pada anotasi CI agar jejak kegagalan terbaca. Tidak mengubah jalur kamera.

## 2.3 · Live View · dari main 30d4b36c48dab7645198f52d2fcf18da3a323400

Branch v2.3-liveview. Turunkan interval EVF dan pembacaan UI ke 33 ms. Kecilkan hanya EVF di atas lebar 960 px dengan WIC Windows dan JPEG kualitas 70 sebelum base64. Validasi Pillow pada frame pertama dan tiap 30 frame berikutnya. Panel uji menghitung event baru selama dua detik, menampilkan ukuran JPEG dan menutup koneksi. Uji simulator terbatas pada proyek latihan. Tidak menambah paket atau mengubah jalur jepret, transfer JPEG dan render.

Lokal 1366 × 768, transport pembanding 9,11 → 30,50 fps. Simulator melalui worker sampai elemen gambar 27,79 fps. Kit 40/40, lint, build Angular, preferensi proyek dan PTP sintetis lulus. Regresi lengkap serta uji WIC dan EXE di Windows dalam verifikasi. R50 fisik pada resolusi semula NOT RUN. Menunggu audit Muse, uji Bos, ACC dan merge oleh pemilik sebelum cabang 2.4.

### 2.3 · Ketepatan waktu EVF dan pengambilan artifact dari f94387c

[Run awal](https://github.com/garulangit/tejo-idstudio/actions/runs/52849159664) mencatat EVF sintetis Windows 20,83 fps. JPEG pratinjau 1600 × 1200 turun dari 125.698 ke 35.447 byte pada 960 × 720. JPEG jepret sintetis 2400 × 3200 identik. Build, smoke dan unggahan lulus. Langkah unduh pada detik yang sama gagal menemukan nama artifact, sedangkan API mencatat ID 18281486575. Ambil dengan ID dari langkah unggah setelah jeda publikasi. Pertahankan pemeriksaan SHA-256, ekstraksi dan eksekusi ulang EXE.

Untuk memperbesar margin terhadap 20 fps, gunakan timer lokal Windows resolusi tinggi saat menunggu 5 ms di antara pemeriksaan EVF. Tetap gunakan Sleep(5) saat transfer dan jika timer tidak tersedia. Tidak mengubah resolusi sistem. Lulus lokal 42 tes Python, termasuk 38 lama, PTP dan Node. Pengujian UI 100/125/150% serta perbandingan blok jepret dan transfer terhadap main lulus. Ulangi verifikasi di Windows.

### 2.3 · Bukti untuk audit

[Pengukuran dan tangkapan layar](docs/2.3/LIVEVIEW.md) memisahkan kecepatan penerimaan frame, pemuatan gambar di UI dan uji fisik yang masih NOT RUN. Perbarui panduan operator dan laporan QA dalam ZIP evaluasi. Periksa anotasi Actions pada SHA terakhir untuk angka bridge Windows serta checksum paket yang telah diunduh ulang. Keputusan logo dan signing tetap di tangan Bos.

## 2.4 · Evaluasi lapangan dari main 047fd95d4e69706950154ecfde40b64642eead78

Branch v2.4-production setelah merge PR #5. Tes baru membandingkan halaman dupleks dan PDF gabungan dengan PDF sumber pada 300 dpi. Kedua tes awal gagal. Penggabungan PyMuPDF menghilangkan Group/Transparency yang menggunakan profil DefaultCMYK templat. Isi halaman dan ukuran masih sama, namun perbedaan kanal RGB pada master belakang mencapai 28. Pertahankan grup dengan referensi profil ICC milik dokumen tujuan. Setelah perbaikan, dua tes lulus, 4/4 halaman dupleks dan 2/2 halaman gabungan sama persis dengan raster sumber. Tidak mengubah templat, QR, renderer, jepret atau transfer. Cetak dan pindai QR fisik NOT RUN.

### 2.4 · Bukti uji dan paket Windows x64

Versi 2.4.0. Lokal dengan Python 3.12, Node 24 dan Chromium. PASS 40/40 hash KIT, tools/check_kit.py, npm run lint, npm run build, npm test (46 tes), 1 tes Node dan PTP sintetis. Tes sepuluh sesi mencocokkan 10 JPEG unik, sesi, revisi dan 20 PDF setelah buka ulang. Saat EVF terus terputus, UI berhenti setelah 3 percobaan pada jalur yang sama. Satu perintah per kegagalan transfer, 0 pengulangan. Tes Playwright alur operator dan ekspor lulus pada 7 konfigurasi dalam dua tema. Lihat [QA](QA.md) dan [catatan rilis](docs/2.4/CATATAN-RILIS.md).

Tidak ada dependensi tambahan. Sertakan panduan, checklist, catatan rilis, QA dan 8 tangkapan aplikasi berdata sintetis dalam ZIP. Verifikasi SHA-256, isi unduhan dan eksekusi ulang di Actions pada SHA PR. Hasil lengkap dan tautan artifact dicatat di PR. Seluruh 11 skenario [lapangan](docs/2.4/LAPANGAN.md) NOT RUN. Izin adaptasi logo dan kebijakan signing belum diputuskan Bos. Tanpa merge atau rilis produksi oleh agen.

## Skema 3
Kolom employee.n dan kunci relasi aktif memakai UUID. employee.nik berindeks unik NOCASE. Riwayat revision.d menyimpan teks pada saat persetujuan. Job dan artifact mengikuti ID revisi. Transfer dan capture mengikuti sesi. Pencarian NIK masih tersedia di batas UI. Pemilihan massal dikosongkan setelah koreksi. Skema lama dibuka melalui salinan. Lihat QA.md untuk uji sumber asli.

## Versi 2.6.0
Tonggak sebelumnya bcb4455730d2f09273f5a3ec380bf8efef30a399. [Windows dan Linux](https://github.com/garulangit/tejo-idstudio/actions/runs/53039558184) lulus. SHA-256 ZIP portable CB6546A91D46E742E087DDDE33BA6DBED4DBAF9078460CD7C124D6BB1E976039. Bukti 2.5 tetap di docs/2.5.

Skema 4 menyimpan blob media berdasarkan SHA-256, manifest immutable, draf, versi per UUID dan versi per revisi. API worker dijembatani ops.json dan preload.cjs. Versi desain lama tanpa assignment tetap memakai jalur renderer asli. Cakupan kosong pada applyLayout berarti semua kru. Worker memberi token pratinjau terikat proyek, UID, versi dan revisi sebelum menerima konfirmasi.

## Auto Center · 2.5 dan 2.6

Bos menyetujui OpenCV Headless, NumPy, YuNet ONNX dan dependensi pendukung. Model 2023mar diverifikasi terhadap pointer Git LFS resmi. Kode bersama di framing.py, autocenter.py dan center.ts memproses foto satu per satu. Penulisan tetap di worker. build.ps1 menyertakan model dan lisensi. Jalankan tools/prepare25.py pada checkout bersih terpisah di bcb4455730d2f09273f5a3ec380bf8efef30a399 untuk menghasilkan paket skema 3 dengan AI dari PR yang sama. tools/ai25.patch memuat penyesuaian integrasi khusus berkas tonggak awal. Versi 2.6 langsung memakai skema 4 dan renderer template. Dua paket tetap bernama sesuai tonggaknya. Bedakan hasil lama dan baru lewat ID run dan SHA256SUMS.txt.

## PR #7 · Koreksi setelah audit bd5669b

Sebelum perbaikan, 20 tes fokus lama lulus dan 4 regresi baru gagal (Undo, fitur nonaktif, lokasi cadangan dan batch campuran). Apply mengabaikan crop identik dan memvalidasi pengaturan dalam transaksi. Undo tetap tersedia. Titik-Crop menyimpan DB dan manifest privat di dalam proyek. Pemulihan memeriksa hash foto asal. Cadangan lengkap tetap terpisah. Koreksi dan template juga menyimpan cadangan otomatis di dalam proyek. Penyesuaian 2.5 mengikuti tools/ai25.patch. Tidak ada perubahan pada transport kamera atau dependensi.

Uji lokal pada kedua versi memakai fixture dari 2bf82e1. Masing-masing jalur migrasi proyek dan pemulihan cadangan memeriksa 12 UUID, 11 hash, 10 foto aktif, dua kru tanpa foto, pertukaran NIK dan 20 PDF simulasi. Bukti Windows dan checksum final mengikuti run di PR. Akses laptop operator serta izin cadangan lama tetap harus diperiksa di lapangan.

### UUID v2.6

UUID template baru berada di siku kanan bawah Card dan Board dengan opasitas 40% tanpa kotak latar. Cek gambar uuid-card-300dpi.png dan uuid-board-300dpi.png sebelum cetak. Pemeriksaan raster mengungkap subset Poppins NIK digunakan ulang sehingga sebagian glif hilang walaupun pencarian PDF berhasil. Buka ulang PDF preset di memori sebelum menambahkan lapisan. Tes mencocokkan seluruh 36 glif, batas tinta sesudah simpan dan render 300 dpi serta jumlah objek gambar vektor terhadap desain acuan. Hasil fisik tetap perlu cetak uji.
