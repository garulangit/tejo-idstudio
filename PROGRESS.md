# Catatan kelanjutan

Snapshot awal memuat kit dan belum memuat executable. Sumber acuan berada pada branch main. Tes kit hanya menguji fondasi. Jangan menyimpulkan status aplikasi dari nama versi di mapping.json.

| Fase | Sasaran | Status awal |
| --- | --- | --- |
| 01 | v0.1 desktop dan basis data | Belum dikerjakan |
| 02 | v0.2–0.3 karyawan dan presensi | Belum dikerjakan |
| 03 | v0.4 studio dan transfer JPEG | Belum dikerjakan |
| 04 | v0.5–0.6 editor foto dan template | Renderer contoh tersedia |
| 05 | v0.7–0.8 ekspor dan pemulihan | Belum dikerjakan |
| 06 | v0.9 audit dan perbaikan | Belum dikerjakan |
| 07 | kandidat v1.0 dan verifikasi | Belum dikerjakan |

Tambahkan satu catatan setiap fase. Tuliskan waktu, basis SHA, branch, perubahan, perintah dan hasil pengujian, temuan, perbaikan, sisa kerja, serta penyimpanan terakhir yang telah dikonfirmasi. Hindari nama asli, NIK dan path komputer operator. Simpan perubahan sebelum tugas dihentikan. Catatan berikutnya boleh menunjuk SHA commit sebelumnya agar tidak mengacu pada hash dirinya sendiri.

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

## 06 — Audit, regresi dan uji beban · 2026-12-29 05:25 UTC · work · basis d492d9a

Linux. ruff check app tests tools/acceptance.py, npm run build dan npm test (2/0/0) PASS. python -m pytest -q 31/0/0 (123,67 dtk), npm --prefix frontend run test:e2e 1/0/0 (1,3 menit), exit 0. tools/acceptance.py --synthetic 600 --out eksternal menjalankan batch awal sampai 600 approval efektif, 1800 kandidat awal dan satu foto ulang (1091,02 dtk). Verifikasi ZIP dan restore penuh dijalankan terpisah pada hasil batch itu. Lihat QA_REPORT.md untuk temuan dan batas uji. Lanjutkan tahap Windows dan catat verifikasi akhir.

## 07 — Packaging dan diagnostik · 2026-12-29 05:28 UTC · work · basis df8ca03

Linux. PyInstaller onedir, app/main.py --diagnostics, --self-test dari sumber dan paket Linux PASS exit 0. ZIP QA 600, 3604 entri, 1200 penanda lulus. Skrip Windows menjalankan suite lengkap, packaging, checksum, smoke launcher dan instalasi pada VM GitHub-hosted. Implementasi menunggu build Windows. T10–T12 belum diterima. Lanjut periksa Actions, restore penuh dan hasil di QA_REPORT.md.

## Verifikasi 8d40c74 · work

Linux PASS 31 pytest (55,16 dtk), 2 Vitest, 1 Playwright (24,2 dtk), kit dan self-test onedir. Pemulihan penuh terkonfirmasi. Windows run 52456757643 FAIL setelah instalasi, tanpa artefak. Host log Actions ditolak oleh proxy. Tambahkan anotasi per langkah lalu uji ulang dari branch work.

### 2dc7c68 · work · 2026-12-29 05:36 UTC

Windows 52457225597 gagal membuka kegiatan uji. Jalur alternatif direproduksi di Linux (1 gagal). Root dinormalisasi setelah pemeriksaan tautan. pytest tests/test_base.py PASS 4/0/0 dalam 2,31 dtk dan --self-test exit 0. Periksa ulang Actions.

### 9acf8eb · work · 2026-12-29 05:40 UTC

Run 52457682962 lolos --self-test sumber dan EXE Windows, gagal E2E Playwright. Tambahkan diagnostik tahap browser dan lindungi jeda antara port diumumkan dan Uvicorn siap. Pemeriksaan Linux 32 pytest dan E2E lulus pada 9acf8eb.

## Hasil akhir · work · 2026-12-29 06:02 UTC

- Sumber kandidat **f271a6fa34aeb2db690bbe7e3ae2563707ed4dae** di origin/work, basis origin/main 5176e39. Commit setelahnya hanya dokumentasi. Tidak ada merge atau rilis publik.
- [Windows run 52458314221](https://github.com/garulangit/tejo-idstudio/actions/runs/52458314221) PASS. [Artefak 18118829823](https://github.com/garulangit/tejo-idstudio/actions/runs/52458314221/artifacts/18118829823) memuat hasil skrip build installer, portable, panduan dan checksum. Retensi GitHub sampai 12 Januari 2027 06.00 UTC menurut API saat pemeriksaan.
- Uji Linux ulang dari 9acf8eb dengan tools/acceptance.py --synthetic 600 --full-backup --out di luar repo, exit 0, 1552,06 dtk, 32 pytest, 1 Playwright dan validasi batch penuh lulus. Di f271a6f Playwright lulus ulang (44,0 dtk). Lihat QA_REPORT.md.
- Langkah berikutnya untuk TI adalah verifikasi hash unduhan, uji Windows bersih, penerimaan operator dan cetak di perangkat tujuan. Salin docs/evidence.example.json ke evidence/run.json dan lengkapi bukti untuk satu SHA yang sama. Jalankan tools/check_release.py. Tetap HOLD untuk operasi nyata sampai semua gerbang penerimaan terpenuhi.

### v1.1 01–02 Master Board dan migrasi desktop
Basis work 77c44b7 bersih. Baseline 32 pytest, 2 Vitest. Audit docs/Board-v11.md. Uji desain dan keluaran 4 lulus, migrasi dan regenerasi Board 1 lulus. Simulasi multihari dimulai.

### v1.1 03–05 Desktop, antrean dan draft lintas hari
Hub mengingat kegiatan, draf SQLite, validasi pratinjau aktif dan karantina. Lint lulus. Tes restart, konflik, idempotensi, hari WIB dan drive hilang lulus. Regresi penuh berjalan.

### v1.1 04–06 Studio cepat dan ekspor versi
Uji UI awal gagal saat klik simulasi bersamaan penulisan Hadir. Tombol ditahan ketika sibuk, tes memeriksa NIK antrean sebelum jepretan kedua. Build frontend dan self-test sumber lulus. Uji multihari proses baru 120/480 lulus.

### v1.1 07 Kandidat Windows desktop
Regresi backend 33 lulus dan restart tambahan lulus. Penunjuk status batch dan gerbang perangkat di QA_REPORT.md. WebView2 dan fallback localhost tetap dipakai.

### v1.1 Regresi konkurensi UI dan versi ekspor
Reproduksi saat beban batch. Panggil terlihat sebelum Hadir selesai. Kunci kontrol saat mutasi, pertahankan versi draft terbaru, batasi piksel pratinjau saja, pisahkan uji JPEG, migrasikan riwayat paket dan cegah duplikasi ekspor susulan. Empat tes desktop, lint dan build Vue lulus. PR #1 ke work.
