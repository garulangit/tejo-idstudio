# Tejo Card Studio 2.1.0 · Kamera Live dan dua tema

Revisi antarmuka d216beb dari PR #3. [Penggunaan](../../README.md) · [SDK](SDK.md) · [Kamera](KAMERA.md) · [Pembanding versi awal](QA.md)

| Gelap bawaan | Terang |
|---|---|
| ![Kamera Live gelap](tema/dark-1366-100-kamera.png) | ![Kamera Live terang](tema/light-1366-100-kamera.png) |
| ![Tinjauan gelap](tema/dark-1366-100-tinjau.png) | ![Tinjauan terang](tema/light-1366-100-tinjau.png) |

## Galeri sintetis

| Ruang kerja | Gelap | Terang |
|---|---|---|
| Proyek | [Gelap](tema/dark-1366-100-proyek.png) | [Terang](tema/light-1366-100-proyek.png) |
| Data Kru | [Gelap](tema/dark-1366-100-kru.png) | [Terang](tema/light-1366-100-kru.png) |
| Formulir dan validasi | [Gelap](tema/dark-1093-125-validasi.png) | [Terang](tema/light-1093-125-validasi.png) |
| Kamera Live | [Gelap](tema/dark-1366-100-kamera.png) | [Terang](tema/light-1366-100-kamera.png) |
| Foto dan dua pratinjau | [Gelap](tema/dark-1366-100-tinjau.png) | [Terang](tema/light-1366-100-tinjau.png) |
| Foto Manual | [Gelap](tema/dark-1366-100-manual.png) | [Terang](tema/light-1366-100-manual.png) |
| Photo Merge | [Gelap](tema/dark-1366-100-merge.png) | [Terang](tema/light-1366-100-merge.png) |
| Antrean tinjau | [Gelap](tema/dark-1366-100-antrean.png) | [Terang](tema/light-1366-100-antrean.png) |
| Produksi | [Gelap](tema/dark-1366-100-produksi.png) | [Terang](tema/light-1366-100-produksi.png) |
| Pengaturan | [Gelap](tema/dark-1366-100-pengaturan.png) | [Terang](tema/light-1366-100-pengaturan.png) |
| Cadangan dan Pemulihan | [Gelap](tema/dark-1366-100-cadangan.png) | [Terang](tema/light-1366-100-cadangan.png) |
| Bantuan | [Gelap](tema/dark-1366-100-bantuan.png) | [Terang](tema/light-1366-100-bantuan.png) |
| Tentang | [Gelap](tema/dark-1366-100-tentang.png) | [Terang](tema/light-1366-100-tentang.png) |

## Rancangan

Navigasi berurutan tetap ada dengan garis aktif tipis. Permukaan kerja netral, tanpa warna hijau penuh. Warna dipakai untuk fokus, status, penanda rute dan garis bawah mode. Kuning menandai latihan serta pemicu kamera. Foto, JPEG dan ID Card/Board tidak diberi filter tema. Identitas terlihat di atas foto, panel kanan memuat kontrol dan rincian tambahan jika cukup lebar. Tampilan sempit memakai tiga kolom bukti dan laci kontrol. Klik foto atau tekan Enter pada pratinjau terfokus untuk memperbesar.

| Token | Gelap | Terang |
|---|---|---|
| Latar dan navigasi | #090909 / #0D0D0D | #F5F6F7 / #FFFFFF |
| Permukaan dan bidang timbul | #141414 / #191919 | #FFFFFF / #FAFAFA |
| Sorot dan garis | #202020 / #262626 | #F0F1F3 / #E4E4E7 |
| Teks utama dan sekunder | #F5F5F5 / #A1A1AA | #18181B / #71717A |
| Aksen | #34D399 / #FACC15 | #047857 / #CA8A04 |

Perhitungan sRGB pada sampel teks utama 16,90 dan 17,72. Teks sekunder di atas sorot 6,36 dan 5,67, dengan token detail terang #5E5E68 agar terbaca. Hijau pada bidang timbul gelap 9,15 dan pada sorot terang 4,85. Warna peringatan terang #835A03 pada putih 6,12. Kontras garis kontrol 3,71 pada bidang timbul gelap dan 3,52 pada latar terang. Kontrol memakai radius 6–9 px dan transisi 150 ms, dimatikan pada reduced motion. Skrip lokal memulihkan tema sebelum CSS dan Angular. Jendela Electron dimulai dengan latar gelap, lalu ditampilkan ketika siap.

## Regresi

- PASS Chromium dengan 600 identitas sintetis pada setiap konfigurasi. Pengalihan tema dan persistensi setelah muat ulang, ukuran dokumen, tombol utama, pencarian, kamera, retake, filmstrip, dua desain, produksi dan utilitas. Dua belas layar × dua tema × 12 konfigurasi serta dua gambar validasi menghasilkan 290 PNG. Di Git disimpan 26 contoh. Nama file memuat lebar CSS dan persentase skala.
- PASS pemeriksaan visual kedua tema, termasuk ruang 911 × 512. Tombol utama tetap tersedia, panel sekunder dan tabel panjang bisa digulir sendiri. Label jalur operator menjadi Kamera Live. Model fisik muncul dari respons perangkat. Tema gelap tetap dominan hitam.
- Jalur cepat simulator menggunakan satu pengisian NIK, **nol klik, dua perpindahan fokus, tiga tombol** (Enter, Spasi, Enter) dan kembali ke pencarian. Sebelum sambungan otomatis, satu klik dan tiga perpindahan fokus. Waktu otomatis lokal berkisar 1.877–3.170 ms, termasuk panggilan worker 1.296–1.804 ms. Pada 1366 × 768 skala 100%, 2.469 ms total termasuk 1.588 ms worker. Satu pengukuran per konfigurasi, bukan tolok ukur kecepatan manusia.
- PASS simulasi transport terpisah menggunakan state proyek nyata dan respons kamera buatan. Deteksi tanpa hadir, baterai 85%, ISO 100 ke 200, fokus, putus EVF, satu kali sambung ulang tetap EDSDK, NIK tidak berganti, kegagalan transfer menghasilkan tepat satu perintah shutter. Ini tidak memuat DLL Canon.
- PASS lint, build, 29 unittest termasuk 7 integrasi, kit dan checksum. Tes tambahan menolak x86, DLL diubah, nama ganda, traversal, arsip rusak, probe atau impor saat sesi aktif. Uji MSVC pertama gagal karena target test_runtime belum menerima definisi sintetis. Setelah perbaikan [run Windows dan Linux](https://github.com/garulangit/tejo-idstudio/actions/runs/52506364581) lulus.
- Saat audit, pengujian pemulihan perlu menanggapi dialog konfirmasi bertema dan pemilih ISO memerlukan nama aksesibel eksplisit. Uji ulang keduanya lulus.
- PASS [Windows Server 2022 pada d216beb](https://github.com/garulangit/tejo-idstudio/actions/runs/52507507392/job/162444645180) tema gelap/terang, lebar dokumen, faktor skala Electron 1, 1,25 dan 1,5, unduh ulang, SHA-256 dan smoke EXE terkemas. Windows dan Linux diuji terpisah. Skala Chromium adalah simulasi piksel. Uji paket Windows menggunakan parameter Electron pada layar awal. Verifikasi perubahan skala sistem Windows langsung, monitor fisik, pembaca layar, driver kamera, EOS Utility dan cetak tetap perlu dilakukan di lokasi.

| Resolusi target | CSS 100% | CSS 125% | CSS 150% |
|---|---|---|---|
| 1366 × 768 | 1366 × 768 | 1093 × 614 | 911 × 512 |
| 1536 × 864 | 1536 × 864 | 1229 × 691 | 1024 × 576 |
| 1920 × 1080 | 1920 × 1080 | 1536 × 864 | 1280 × 720 |
| 2560 × 1440 | 2560 × 1440 | 2048 × 1152 | 1707 × 960 |

Untuk merekam ulang dari v2 setelah build, aktifkan lingkungan Python dan jalankan perintah berikut di Linux.

```sh
CHROMIUM=/usr/bin/chromium ALL_SCALES=1 TEJO_SHOTS=/tmp/tejo-tema npm run test:ui
```

Hanya gunakan data sintetis. Untuk paket Windows, lihat anotasi job Windows di PR dan checksum dari unduhan yang sama.
