# Live View 2.3.0 · Hasil uji dan batas pengukuran

Basis `main` pada `30d4b36c48dab7645198f52d2fcf18da3a323400`, PR #4. Branch `v2.3-liveview`. Hanya data sintetis. Angka di bawah diukur dengan Chromium 156.0.8078.79 pada Linux, Node 24.22.3 dan Python 3.12.14.

## Hasil lokal

Ambang uji sintetis adalah 20 fps. Pada tampilan 1366 × 768, dua JPEG yang sama diputar bergantian melalui transport uji. Laju gambar termuat naik dari **9,11 ke 30,50 fps**. Alur simulator dengan worker aktif mencapai **27,79 fps** pada tampilan yang sama.

| Versi | Skala | Sumber → elemen gambar | Gambar termuat | Selang pertama–terakhir (ms) | fps |
|---|---:|---|---:|---:|---:|
| 2.2.0 | 100% | Transport JPEG | 36 | 3.839,9 | 9,11 |
| 2.3.0 | 100% | Transport JPEG | 122 | 3.967,3 | 30,50 |
| 2.3.0 | 100% | Simulator melalui worker | 112 | 3.994,2 | 27,79 |
| 2.3.0 | 125% | Transport JPEG | 117 | 3.962,8 | 29,27 |
| 2.3.0 | 125% | Simulator melalui worker | 109 | 3.967,4 | 27,22 |
| 2.3.0 | 150% | Transport JPEG | 116 | 3.971,9 | 28,95 |
| 2.3.0 | 150% | Simulator melalui worker | 98 | 3.974,5 | 24,41 |

- **Transport JPEG** mengganti hanya permintaan frame pada pengujian dengan JPEG sintetis 000001 dan 000002 berukuran 720 × 960. Ini mengisolasi pengaruh perubahan interval renderer. Simulator 2.2 sendiri menunggu 250 ms sebelum membuat pola berikutnya.
- **Simulator melalui worker** menggunakan proses simulator, JSON Lines, pembaca Python, respons `frame` dan aplikasi Angular. Playwright menjembatani panggilan desktop ke worker. Kedua uji UI menghitung event `load` pada gambar Live View dengan lebar valid selama empat detik. Rumusnya `(jumlah gambar − 1) × 1000 / selang ms`. Hasil dipengaruhi penjadwalan serta beban PC. Pengukuran ini tidak mencakup pemindaian piksel oleh monitor.
- **Panel diagnostik** mengukur jumlah event EVF baru yang diterima dalam dua detik sesudah frame pertama, dibagi durasi aktual. Ukuran adalah byte JPEG terakhir dibagi 1.000, sebelum pengodean base64. Pembacaan berulang atas frame yang sama tidak menambah hitungan. Koneksi ditutup sesudah uji, tanpa jepret, berkas foto atau presensi. Pada 100%, panel mencatat 30,0 fps dan 18,1 KB/frame.
- **Windows** menggunakan bridge uji dan DLL sintetis. `check_bridge.py` memeriksa EVF kecil identik, dimensi hasil perkecilan, ukuran yang turun, ambang 20 fps dan byte hasil jepret. Angka per revisi tersedia di anotasi [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/tj-id-v2-windows.yml). DLL uji tidak ikut dalam aplikasi.

## Bukti tampilan

[Sebelum · 2.2 pada 100%](dark-1366-100-sebelum-uji.png) · [Sesudah · 2.3 pada 100%](dark-1366-100-diagnostik.png) · [125%](light-1093-125-diagnostik.png) · [150%](dark-911-150-diagnostik.png)

![Panel hasil simulator tanpa presensi, 100 persen](dark-1366-100-diagnostik.png)

## Ruang lingkup dan regresi

- Bridge menjadwalkan EVF setiap 33 ms. Saat Live View aktif, timer lokal Windows mencegah pembulatan jeda 5 ms antarperiksa jika sistem mendukungnya. Saat ada jepretan tertunda, interval tetap 35 ms dan proses penyimpanan JPEG tetap memakai hasil transfer. Hanya cabang `camera.frame()` melewati Windows Imaging Component bawaan Windows. JPEG lebih lebar dari 960 px diperkecil proporsional ke lebar 960 px dan dikodekan pada kualitas 0,70. JPEG yang lebih kecil atau sama diteruskan apa adanya. Pemeriksaan dimensi 16 megapiksel dilakukan di bridge.
- Renderer memeriksa frame tiap 33 ms dengan paling banyak satu permintaan berjalan. Pemantauan folder dan antrean di luar sesi kamera tetap 110 ms. Simulator memindahkan penanda hijau setiap frame di atas pola sintetis. Hasil jepret simulator tetap memakai generator foto tersendiri.
- Python memeriksa stream, urutan, base64, batas byte dan awal JPEG. Pillow memeriksa frame diterima ke-1, 31, 61 dan seterusnya. Tidak ada perubahan pada validasi JPEG jepret, token, identitas, transfer, desain maupun ekspor. Saat uji gagal atau aliran berhenti, panel menampilkan galat.
- Regresi lokal lulus 42/42 tes Python, termasuk 38 tes lama dan 4 tes baru. Tiga pemeriksaan Pillow untuk 61 frame diterima. Kasus mencakup ID stream berbeda, nomor urut lama, data rusak, aliran macet, pemutusan dan isolasi proyek latihan. Lulus juga 40/40 hash kit, pemeriksaan templat, lint, build Angular, 1 tes preferensi dan transport USB PTP sintetis.

## Reproduksi

Dari folder `v2`, gunakan lingkungan pengembangan sesuai README. Contoh di Linux dengan Chromium lokal.

```sh
npm run build
npm test
CHROMIUM=/usr/bin/chromium TEJO_SHOTS=/tmp/tejo-evf WIDTH_TEST=1366,1093,911 npm run test:live
CHROMIUM=/usr/bin/chromium npm run test:ui
```

Untuk pembanding, buat salinan terpisah dari basis 2.2. Salin hanya `tools/ui/run.cjs` dan `tools/ui/live.cjs` dari 2.3 ke salinan itu, bangun UI 2.2, lalu jalankan `node tools/ui/run.cjs --live --baseline`. Mode pembanding mengharuskan hasil 8 hingga kurang dari 10 fps. CI 2.3 mengharuskan setidaknya 20 fps. Windows menjalankan `pwsh -File ./build.ps1` dan memeriksa isi ZIP yang diunduh kembali.

## Gerbang Bos sesudah audit Muse

**NOT RUN** pada EOS R50 fisik untuk versi ini. Hasil uji 2.1 tidak membuktikan kelancaran 2.3.

1. Kembalikan resolusi dan kualitas jepret kamera ke pengaturan semula. Catat dimensi harapan, firmware, jalur USB Windows atau EDSDK dan SHA aplikasi.
2. Di Foto → Kamera Live sebelum memilih kru, klik **Uji Live View**. Catat fps, KB/frame, dan model yang dilaporkan. Tombol **Uji simulator** hanya untuk latihan.
3. Pilih NIK uji. Amati gerakan subjek, respons dan kemungkinan jeda. Ambil foto lalu ulangi. Periksa dimensi JPEG asli, detail, kecocokan NIK serta pratinjau ID Card dan ID Board.
4. Catat hasil dan kendala pada PR. Fase 2.4 menunggu audit Muse, pengujian fisik, ACC Bos dan merge oleh pemilik.
