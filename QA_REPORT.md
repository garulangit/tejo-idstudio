# Desktop 1.1.0-rc · satu laptop
Basis work 77c44b7. Kandidat uji, produksi ditahan. Hasil batch per build berada di summary.json. Skrip Windows mensyaratkan jumlah unik 120, 255, 600 setelah satu impor dan satu foto ulang, dua berkas gabungan, 1.200 penanda dan validasi isi ZIP. Paket simulasi menggunakan Oswald bertanda. Periksa commit pada Test-Report dan hasil job sebelum menggunakan artefak.
## Bukti awal Linux
Baseline 32 pytest dan 2 Vitest. Regresi backend 33 pytest lulus serta uji tambahan restart terfokus lulus. Self-test sumber berhasil. Uji antarmuka awal mendapati aksi simulasi terlewat ketika presensi belum selesai. Tombol kini ditahan saat sibuk dan tes menunggu konfirmasi NIK. Seluruh pengujian berupa data sintetis. Detail run berikutnya dicatat di PROGRESS.md.
## Penerimaan terpisah
Belum ada uji interaktif EXE pada laptop tujuan, EOS Utility dan R50 fisik, Impact produksi atau proof. Uji dua kali buka EXE, dialog pilih folder, keluar dan masuk ulang, kabel terlepas saat transfer, dua hari dengan jam WIB, restore disk kedua, cetakan dan QR. Periksa vendor ZIP tanpa data sumber. Dokumentasikan bukti untuk SHA kandidat.
## Arsip pengujian v1.0

## 01 — Fondasi desktop lokal · 2026-12-29 04:57 UTC · work · basis 5176e39

Linux Python 3.12.14, Node 24.22.3. main remote = 5176e39. Setup npm gagal di cache home, berhasil dengan cache workspace. tools/check_kit.py PASS (3 PDF, 600 baris, 1800 layout, Oswald). python -m pytest -q PASS 2/0/0 (1,52 dtk), npm --prefix frontend run build PASS (exit 0). API, buka ulang, lock, izin, preview sintetis. CDN Chromium 403, gunakan Chromium sistem untuk E2E. Checkpoint lokal. Berikutnya impor.

## 02 — Karyawan dan presensi · 2026-12-29 04:59 UTC · work · basis 71dfcc7

Linux. python -m pytest -q PASS 4/0/0 (1,89 dtk), npm --prefix frontend run build PASS exit 0. T01/T02 impor ulang 600, bentrok, transaksi paralel, lewati dan ganti hari. Checkpoint lokal. Berikutnya kunci sesi dan watcher.

## 03 — Studio, transfer, karantina · 2026-12-29 05:02 UTC · work · basis 62e9a0b

Linux. python -m pytest -q PASS 6/0/0 (18,24 dtk), build Vue PASS exit 0. T02/T03 sesi ganda ditolak, lima mode simulate.py dengan proses terpisah, nama berulang, terlambat, pending dan buka ulang. T11 NOT_RUN. Checkpoint lokal. Berikutnya pratinjau.

## 04 — Desain dan persetujuan · 2026-12-29 05:05 UTC · work · basis 1c911e4

Linux. python -m pytest -q PASS 8/0/0 (21,20 dtk), build Vue PASS exit 0. Simulasi bertanda, EXIF, crop, nama panjang, aksen, versi lama, blok Impact absen, JPEG terlambat dan NIK salah. GrabCut lokal opsional, tanpa model AI tambahan. Uji dua wajah nyata dan Impact belum dilakukan. Checkpoint lokal. Berikutnya render dan pemulihan.

## 05 — Produksi dan pemulihan · 2026-12-29 05:11 UTC · work · basis b56fc88

Linux. python -m pytest -q PASS 10/0/0 (71,43 dtk), npm --prefix frontend run build dan npm audit PASS (exit 0). Uji 2 kru + satu ulang, 17 anggota ZIP dengan dupleks, subset, ruang habis, render ulang, QR 150/300, restore, penolakan traversal. Fase 01–04 sudah di origin/work. Berikutnya audit dan penyelesaian simulasi 600 yang sedang berjalan.

### Audit integrasi atas d492d9a

Lingkungan Linux x86-64, Python 3.12.14, Node 24.22.3, npm 11.19.1, Chromium 156 sistem. Versi Python di constraints.txt dan npm di frontend/package-lock.json. Data hanya workbook kit dan pola JPEG. ZIP masukan diverifikasi CRC, 57 berkas identik dan empat BAT hanya berbeda akhir baris. Tidak ada materi tambahan lokal dalam build.

| Uji | Hasil yang diamati |
| --- | --- |
| T01–02 | 600 NIK tetap teks, duplikat, formula, koreksi, transaksi bersamaan, nomor harian, sesi tunggal. |
| T03 | Lima mode simulator proses terpisah, overwrite nama sama, dedup lintas sesi, pemulihan pending dan penolakan transfer terlambat. Putus USB fisik belum diuji. |
| T04–05 | Orientasi, matte alfa, GrabCut, validasi crop dan PPI, penanganan nol wajah dan dua deteksi (dua deteksi disimulasikan), NIK, aksen, overflow, SHA master dan blok Impact. Belum mengukur kualitas pada wajah nyata. |
| T06–07 | Jalur aplikasi dari XLSX ke persetujuan, penggantian versi, PDF vektor, PNG dan JPEG 300 dpi. Skenario 2 kru + sesi ulang, ZIP parsial, dupleks, QR 150/300, render ulang, disk tidak cukup dan hash rusak. Simulasi melewati jalur impor JPEG manual dan mempercepat masa tenang hanya di harness tanpa watcher. Antrean diproses oleh pool sintetis dengan fungsi render aplikasi. |
| T08 | Empat proses anak dihentikan di batas salin JPEG, approval sebelum commit, penulisan ZIP dan backup. Buka ulang, integrity_check, foreign_key_check, resume, foto dan versi, enam jenis arsip rusak. |
| T09 | Playwright dengan backend asli dan tujuan selain loopback diblokir. 1366×768, 1920×1080, lebar 1093 pada zoom CSS 125%, tema gelap, tampilan ulang, F2, Esc dan Ctrl+Enter. Ini belum membuktikan skala WebView2 pada Windows. |

Regresi yang ditemukan dan diatasi

- Tiga gagal, satu lulus pada tests/test_safety.py (3,72 dtk). Setelah kunci permintaan diikat ke fingerprint operasi, status revisi mempertimbangkan alasan foto ulang dan antrean nonaktif dilepas, empat lulus (4,80 dtk). Pemakaian ulang arsip kemudian diuji khusus untuk karyawan yang sama.
- Chromium memperlihatkan label Siap cetak pada backup serta ruang kosong sesaat sebelum foto termuat. Status tugas dialihkan ke Selesai dan uji menunggu foto tampil. Nomor pola tes diberi penjelasan. Build dan Vitest 2/0/0, Playwright 1/0/0 (44,3 dtk) saat regresi kedua.
- Pemindai menang sebelum event OS pada JPEG lambat saat beban tinggi. pytest 29 lulus dan 1 gagal (113,70 dtk). Konfirmasi event susulan hanya selama pending dalam sesi yang sama. Tes tanpa event harus tetap masuk karantina. Pengujian terarah 3/0/0 (24,72 dtk).
- Startup headless gagal saat opsi --backup ditambahkan setelah parse_args. Urutan diperbaiki. Shutdown dari E2E memakai permintaan lokal terautentikasi agar proses render ditutup terlebih dahulu.
- DeprecationWarning dari TestClient FastAPI dengan httpx. Tidak menghambat pengujian. npm audit 0 kerentanan yang dilaporkan, pip check lulus. Vite menyisakan URL /fonts/400 dan /fonts/700 karena disajikan server lokal dari aset kit.

## 06 — Audit, regresi dan uji beban · 2026-12-29 05:25 UTC · work · basis d492d9a

Linux. ruff check app tests tools/acceptance.py, npm run build dan npm test (2/0/0) PASS. python -m pytest -q 31/0/0 (123,67 dtk), npm --prefix frontend run test:e2e 1/0/0 (1,3 menit), exit 0. tools/acceptance.py --synthetic 600 --out eksternal menjalankan batch awal sampai 600 approval efektif, 1800 kandidat awal dan satu foto ulang (1091,02 dtk). Verifikasi ZIP dan restore penuh dijalankan terpisah pada hasil batch itu. Lihat QA_REPORT.md untuk temuan dan batas uji. Lanjutkan tahap Windows dan catat verifikasi akhir.

### Verifikasi skala penuh

Sesi Linux terpisah untuk batch awal saat implementasi fase 05, kemudian fungsi verify_batch pada checkpoint 06 atas arsip yang sama. Verifikasi 600 NIK dan SHA JPEG terpilih, 1.200 penanda piksel pada dua PDF gabungan masing-masing 600 halaman, 3.600 keluaran individual, satu belakang byte-identik dan satu petunjuk. Perbandingan daftar 3.604 entri, hash terhadap manifest dan CRC ZIP lulus. Oswald bertanda dipaksakan pada simulasi. T07 produksi dengan Impact tetap NOT_RUN. Batch ini tidak membuktikan kualitas cetak atau kompatibilitas perangkat.

### Build lokal

Pemeriksaan awal --self-test gagal karena parameter action dipakai sebagai nama operasi dan argumen drain. Nama operasi sekarang positional-only. Uji ulang dari sumber --self-test, --diagnostics dan executable Linux onedir lulus, exit 0. Build PyInstaller 6.22.3 Linux memerlukan 48,9 detik. Hanya gunakan hasil runner Windows pada SHA yang dituju untuk kandidat Windows. T10–T12 tetap menunggu penerimaan lapangan.

## 07 — Packaging dan diagnostik · 2026-12-29 05:28 UTC · work · basis df8ca03

Linux. PyInstaller onedir, app/main.py --diagnostics, --self-test dari sumber dan paket Linux PASS exit 0. ZIP QA 600, 3604 entri, 1200 penanda lulus. Skrip Windows menjalankan suite lengkap, packaging, checksum, smoke launcher dan instalasi pada VM GitHub-hosted. Implementasi menunggu build Windows. T10–T12 belum diterima. Lanjut periksa Actions, restore penuh dan hasil di QA_REPORT.md.

Hasil verify_batch dan restore penuh di Linux (239,33 dtk, exit 0) cocok untuk 600 karyawan, 600 presensi, 1.803 foto, 601 approval historis dan 601 job. SHA-256 ZIP simulasi 9f44b54ebf2d0561232166e4b3a15bc220260da23b1990c8ec1fe4c888fa48d2. Uji ulang 8d40c74 PASS kit, pytest 31/0/0 (55,16 dtk), Vitest 2/0/0, Playwright 1/0/0 (24,2 dtk). Windows 52456757643 FAIL exit 1 di langkah build gabungan, akses log lengkap 403.

### 2dc7c68 · work · 2026-12-29 05:36 UTC

Windows 52457225597 gagal membuka kegiatan uji. Jalur alternatif direproduksi di Linux (1 gagal). Root dinormalisasi setelah pemeriksaan tautan. pytest tests/test_base.py PASS 4/0/0 dalam 2,31 dtk dan --self-test exit 0. Periksa ulang Actions.

### 9acf8eb · work · 2026-12-29 05:40 UTC

Run 52457682962 lolos --self-test sumber dan EXE Windows, gagal E2E Playwright. Tambahkan diagnostik tahap browser dan lindungi jeda antara port diumumkan dan Uvicorn siap. Pemeriksaan Linux 32 pytest dan E2E lulus pada 9acf8eb.

## Kandidat f271a6f · 29 Desember 2026

- PASS Linux pada 9acf8eb. Perintah python tools/acceptance.py --synthetic 600 --full-backup --out PATH, exit 0 dalam 1552,06 detik. 32 pytest lulus, 0 gagal, 0 dilewati (53,64 detik), 1 Playwright lulus. 600 persetujuan efektif, 1.800 kandidat awal dan 3 kandidat pada pemotretan ulang, verifikasi 1.200 penanda di PDF, 3.600 file individual, dua gabungan 600 halaman, satu belakang dan petunjuk. Restore ke lokasi baru mempertahankan 600 karyawan, 600 kehadiran, 1.803 capture, 601 versi dan 601 job. SHA-256 ZIP QA ulang 99c3b321555b80c67452c30b494567b9f20af3aa9ca8a0d37c9cd6b7f922b6be. Vitest 2 lulus. Pada f271a6f uji Playwright lokal lulus ulang setelah perbaikan kesiapan socket. Kegagalan Playwright Windows sebelumnya tidak memberikan jejak yang cukup untuk memastikan akar masalah.
- PASS [Windows Actions 52458314221](https://github.com/garulangit/tejo-idstudio/actions/runs/52458314221) untuk f271a6fa34aeb2db690bbe7e3ae2563707ed4dae, windows-2022. Seluruh langkah sukses termasuk tes kit, dependensi, pengujian dan build, serta unggah. Skrip mewajibkan smoke EXE, acceptance 600, 1200 penanda, paket installer dan portable. Uji instalasi otomatis bersyarat pada runner GitHub-hosted. Log rinci dan ringkasan instalasi tidak terbaca dari cloud, sehingga tidak ada klaim penerimaan T10.
- Artefak TJ-ID-Studio-Windows-52458314221-1, 183345644 byte. Digest GitHub SHA-256 be3c89bd843ac6c9668b0c4c48e0f021d194e98054c639f9c6f05aea0a0df96b berlaku untuk arsip unduhan Actions. Unduh ulang dari mesin Linux BLOCKED HTTP 403 pada host penyimpanan. Cocokkan setiap paket dengan SHA256SUMS.txt di dalam arsip saat menerima unduhan.
- NOT_RUN untuk T07 vendor dengan Impact, T10 Windows bersih offline tanpa admin dan verifikasi data pasca-uninstall, T11 R50 serta T12 proof cetak 100%, QR fisik, warna, sisi balik, bleed dan persetujuan penerbit. Tidak ada bukti satu SHA untuk T01–T12 lengkap. Status kandidat pengujian internal, rilis resmi ditahan.
