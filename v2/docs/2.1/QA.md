# Tejo Card Studio 2.1.0 · Laporan QA

**Pembaruan Kamera Live** · [Regresi dua tema dan galeri](TEMA.md) · [Integrasi SDK](SDK.md) · [Kompatibilitas kamera](KAMERA.md)

## Pembanding sebelum revisi dua tema

Kandidat evaluasi internal. Basis `18775a7cbb51e180617e401069b14ebd06076ec0`, v2 sama dengan tag `992a6c1`. Kode, tes dan gambar pada `fbf25f9`. Semua data sintetis. [Audit](AUDIT.md) · [Desain dan asal logo](DESIGN.md) · [Panduan operator](../../README.md) · [Matriks acuan](../05-Penerimaan.md).

## Sebelum dan sesudah

Tinjauan pada ruang kerja efektif 1093 × 614. Pada versi awal, Live View dan hasil jepretan dapat berbeda. Setelah perubahan, bidang utama menampilkan sumber JPEG terpilih bersama dua pratinjau. Angka besar pada gambar simulasi adalah nomor pola uji. Identitas aktif dibaca dari NIK di atas foto.

| Awal | Baru |
| --- | --- |
| ![Tinjauan semula](layar/awal-1093-tinjau.png) | ![Tinjauan sekarang](layar/baru-1093-tinjau.png) |

| Layar | 1366 × 768 · 100% | 1366 × 768 · 125% | 1920 × 1080 · 100% | 1920 × 1080 · 125% |
| --- | --- | --- | --- | --- |
| Proyek | [awal](layar/awal-1366-proyek.png) / [baru](layar/baru-1366-proyek.png) | [awal](layar/awal-1093-proyek.png) / [baru](layar/baru-1093-proyek.png) | [awal](layar/awal-1920-proyek.png) / [baru](layar/baru-1920-proyek.png) | [awal](layar/awal-1536-proyek.png) / [baru](layar/baru-1536-proyek.png) |
| Data Kru | [awal](layar/awal-1366-kru.png) / [baru](layar/baru-1366-kru.png) | [awal](layar/awal-1093-kru.png) / [baru](layar/baru-1093-kru.png) | [awal](layar/awal-1920-kru.png) / [baru](layar/baru-1920-kru.png) | [awal](layar/awal-1536-kru.png) / [baru](layar/baru-1536-kru.png) |
| Kamera | [awal](layar/awal-1366-kamera.png) / [baru](layar/baru-1366-kamera.png) | [awal](layar/awal-1093-kamera.png) / [baru](layar/baru-1093-kamera.png) | [awal](layar/awal-1920-kamera.png) / [baru](layar/baru-1920-kamera.png) | [awal](layar/awal-1536-kamera.png) / [baru](layar/baru-1536-kamera.png) |
| Tinjauan langsung | [awal](layar/awal-1366-tinjau.png) / [baru](layar/baru-1366-tinjau.png) | [awal](layar/awal-1093-tinjau.png) / [baru](layar/baru-1093-tinjau.png) | [awal](layar/awal-1920-tinjau.png) / [baru](layar/baru-1920-tinjau.png) | [awal](layar/awal-1536-tinjau.png) / [baru](layar/baru-1536-tinjau.png) |
| Photo Merge | [awal](layar/awal-1366-merge.png) / [baru](layar/baru-1366-merge.png) | [awal](layar/awal-1093-merge.png) / [baru](layar/baru-1093-merge.png) | [awal](layar/awal-1920-merge.png) / [baru](layar/baru-1920-merge.png) | [awal](layar/awal-1536-merge.png) / [baru](layar/baru-1536-merge.png) |
| Produksi | [awal](layar/awal-1366-produksi.png) / [baru](layar/baru-1366-produksi.png) | [awal](layar/awal-1093-produksi.png) / [baru](layar/baru-1093-produksi.png) | [awal](layar/awal-1920-produksi.png) / [baru](layar/baru-1920-produksi.png) | [awal](layar/awal-1536-produksi.png) / [baru](layar/baru-1536-produksi.png) |

Chromium Linux, viewport CSS 1366 × 768, 1093 × 614, 1920 × 1080 dan 1536 × 864, faktor piksel 1 atau 1,25. Resolusi PNG mengikuti faktor tersebut dan pembulatan. Angular dibundel dengan worker Python asli. Adaptor Playwright lokal mengganti preload dan dialog berkas. Jendela Electron dan DPI Windows perlu verifikasi terpisah.

- Empat ukuran × enam layar baru sama dengan lebar dan tinggi dokumen yang diharapkan. Di 1366 × 768, tinggi dokumen Kru turun dari 6201 menjadi 768 px dan Produksi dari 18279 menjadi 768 px. Tabel memiliki area gulir dan 30 baris per halaman. Pencarian mencapai 000600. Aksi impor, proses, jepret, simpan dan ekspor berada dalam viewport. Cek tambahan Simpan dan Kontrol di 980 × 500.
- Urutan Tab NIK → nama → jabatan, fokus tampak, fokus kesalahan formulir, tombol bernama, menu ringkas, panel koreksi, fokus kembali setelah panel dan simpan, empat utilitas dan navigasi keyboard diperiksa. Nama kontrol diuji lewat pencarian per peran. Pembaca layar belum diuji.
- Rasio kontras dari luminans relatif sRGB untuk pasangan sampel. Teks utama pada kertas 12,22, teks sekunder 5,56, aksi utama 7,43, teks Jepret 8,68, teks sekunder navigasi aktif 5,14. Bingkai fokus pada abu foto 4,70, batas input pada kertas 3,74, batas tombol mode terpilih 3,51, tepi Jepret terhadap kuning 3,05. Status juga memakai teks dan ikon.

## Pengukuran satu sesi

Proyek latihan dengan master 600. Mulai saat pencarian siap, isi 000001 sekali, Enter, klik sambungkan, tunggu Live View, Spasi, tunggu dua desain, Enter hingga fokus kembali. Kedua versi mencatat satu pengisian, satu klik, tiga keydown dan tiga fokus masuk. Nol galat JavaScript. Sesi 000002 versi baru juga diuji sepenuhnya dengan keyboard, termasuk sambung dengan Enter, tombol ditahan, ambil ulang, panah dan simpan.

| Lebar CSS | Total awal / baru (ms) | Worker awal / baru (ms) | Sisa awal / baru (ms) |
| --- | ---: | ---: | ---: |
| 1366 | 2503 / 2559 | 1504 / 1496 | 999 / 1063 |
| 1093 | 2440 / 2414 | 1555 / 1415 | 885 / 999 |
| 1920 | 1975 / 2521 | 1301 / 1472 | 674 / 1049 |
| 1536 | 1925 / 2430 | 1454 / 1394 | 471 / 1036 |

Satu observasi per ukuran dan versi. Worker menjumlahkan durasi panggilan termasuk pengambilan frame. Sisa mencakup penjadwalan, penantian Playwright, input otomatis dan tampilan. Total lebih lama pada tiga ukuran. Versi baru menunggu kedua bukti siap dan memeriksa posisi aksi sebelum konfirmasi. Tidak ada bukti operator manusia bekerja lebih cepat. Keuntungan yang terlihat adalah fokus kembali, keyboard tanpa klik pada sesi kedua dan aksi tetap terlihat.

## Matriks hasil

| Cakupan | Bukti dan batas |
| --- | --- |
| Kit | PASS `check_kit.py` dan seluruh KIT.sha256. Dua pasang format, 600 NIK, tiga PDF, geometri Board 1.1 dan tujuh halaman uji pada 300 dpi. Renderer, templat, QR, kamera native dan v1 tidak berubah. |
| Aplikasi | PASS build Angular, Ruff, 25 unittest Python termasuk 7 integrasi, tes Node pembacaan last.json dan C++20 PTP sintetis. |
| Kompatibilitas 2.0 | PASS salinan proyek sintetis dibuat dengan studio.py tag 992a6c1, satu hadir, satu render selesai dan dua antre. Dibuka di 2.1, diselesaikan, dicadangkan dan dipulihkan. Tiga revisi dan tiga hash sumber sesuai, presensi satu. Skema SQLite tetap versi 2. Prioritas konfigurasi baru diuji tanpa mengubah file lama. |
| T01–T02 | PASS format, XLSX, CSV, NIK teks, reimpor, edit, pencarian master tanpa presensi dan dua nama sama. Enter tidak memilih nama ambigu. Klik 000032 lalu batal menyisakan tepat satu hadir. |
| T03–T05 | PASS manual, berkas awal, kedatangan terlambat, inbox tanpa atribusi, putus proses simulator, timeout, sesi salah, token kedaluwarsa, Spasi ditahan dan dua kandidat. Worker hanya memberi JPEG transfer ke kandidat, EVF tetap untuk tampilan. NOT RUN EOS Utility fisik dan cabut USB. |
| T06–T09 | PASS Merge-3, Merge-600, buka ulang pada 120, 255 dan 600, impor ulang 600. Tidak ada presensi batch. Dua pemeriksaan 600 selesai pada 22,25 dan 30,53 detik sejak awal tes lokal. Campuran 400 simulator + 150 merge + 50 manual, 600 sumber diperiksa dan 450 hadir di layanan. |
| T10–T11 | PASS penghentian sebelum dan sesudah persetujuan, pemulihan render, proyek terkunci, gagal tulis terinjeksi, salinan rusak ditolak, pembatalan ekspor tanpa ZIP akhir. NOT RUN pemadaman fisik dan media penuh nyata. |
| T12–T13 | PASS rotasi per desain, riwayat sesuai NIK, penolakan revisi silang, Board tertahan bila Impact hilang, CSV formula, NIK numerik, jalur keluar dan foto lintas NIK. NOT RUN seluruh variasi EXIF, glif dan junction Windows. |
| T14 | PASS struktur arsip fixture PDF, 13 entri satu orang, dupleks dua halaman, master belakang identik, batal, konfirmasi subset, jumlah berubah dan revisi aktif. Windows dengan Impact terdeteksi juga menjalankan test_manual untuk render dan ekspor satu orang. NOT RUN ZIP produksi penuh 600 orang. |
| T15 | PASS build terkemas Windows Server 2022, metadata, ikon EXE, UI, empat format, simulasi, dua pratinjau, simpan, render, buka ulang, riwayat dan ekstraksi ulang. NOT RUN PC operator bersih tanpa jaringan, Snap, Alt+F4, dialog Windows, DPI dan NVDA. |
| T16–T17 | NOT RUN Canon EOS R50 fisik, EDSDK resmi dan proof cetak. Ikuti [uji kamera 20 sesi](../03-Kamera.md) serta [cek percetakan](../04-Produksi.md) sebelum produksi. |

Render simulasi terpisah dengan `render_soak.py` lulus 600 pasang ID Card dan ID Board dan checksum seluruh hasil. Waktu lokal 261,85 detik, puncak memori 114.765.824 byte, disk 3.192.903.687 byte. Angka ini untuk chart sintetis, tanpa konversi menjadi ZIP vendor.

## Perbaikan setelah pengujian

- Memutar Board saja dapat meninggalkan tombol simpan nonaktif karena gambar kartu identik tidak memicu load kedua. Kedua pratinjau kini diikat ke token baru. Uji rotasi dan penyimpanan ulang lulus.
- Enter di Data Kru pernah mengirim select. Uji gagal sebelum perbaikan dan lulus sesudahnya. Hanya Foto dan Tinjau menerima pemilihan lewat Enter. Tinjau tidak menambah presensi.
- Pengujian dua nama kini menunggu kedua baris tersimpan secara terpisah. Uji tanpa tangkapan layar dan uji dengan rekaman sama-sama dijalankan.
- [Run antara](https://github.com/garulangit/tejo-idstudio/actions/runs/52498282160) gagal pada langkah gabungan Linux. Log penyimpanan tidak dapat diakses dari cloud. Penyebab spesifik belum terkonfirmasi. Langkah dipisah dan pengecekan gambar kini menunggu frame valid. [Run ulang](https://github.com/garulangit/tejo-idstudio/actions/runs/52499479026) melewati alur Playwright, beban campuran dan smoke Windows. Setiap paket memiliki hash sendiri di SHA256SUMS.txt dan anotasi Windows.

## Ulangi pengujian

Dari v2 dengan Python 3.12 dalam venv, Node 24, Chromium dan C++20. Gunakan direktori tes baru. Untuk baseline jalankan `node tools/ui/run.cjs --before` pada commit audit bbb4cb8 dengan Playwright tersedia, sesudah membangun antarmuka versi itu.

```sh
npm ci
npm run setup
sha256sum --quiet -c KIT.sha256
python -B tools/check_kit.py
npm run lint
npm run build
npm test
npm run integration
node --test tools/ui/recent.test.cjs
g++ -std=c++20 -Wall -Wextra -Werror native/test_ptp.cpp -o /tmp/tejo-ptp
/tmp/tejo-ptp
CHROMIUM=/usr/bin/chromium TEJO_SHOTS=/tmp/tejo-qa npm run test:ui
python tools/simulate.py --out sample/Batch --count 600 --delay 0
npm run soak
python mixed.py
python render_soak.py
```

Untuk Windows gunakan `pwsh -File ./build.ps1`. Pengujian ABI memakai DLL sintetis di folder sementara. Build standar melarang SDK, font Impact, data proyek dan DLL uji. Workflow mengunggah paket, mengunduhnya kembali di Windows, memeriksa SHA-256, mengekstrak dan menjalankan EXE lagi. Tautan dan hash paket yang dipilih ada pada PR dan anotasi run terkait. Akses host penyimpanan artefak dari cloud ini dibatasi.
