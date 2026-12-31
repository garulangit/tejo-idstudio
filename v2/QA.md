# Tejo Card Studio 2.3.0 · Verifikasi paket Windows x64

Kandidat evaluasi internal. Periksa SHA-256 ZIP bagian dalam terhadap SHA256SUMS.txt dari unduhan Actions yang sama. Cocokkan juga dengan anotasi job Windows. Lihat QA.txt untuk hasil smoke paket tersebut dan icon.png untuk ikon EXE yang diekstrak.

[Regresi tema 2.1](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/TEMA.md) · [SDK Canon](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/SDK.md) · [Kompatibilitas kamera](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/KAMERA.md) · [Pembanding awal 48 tangkapan layar](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/QA.md) · [Desain dan asal logo](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/DESIGN.md) · [Riwayat QA 2.0](https://github.com/garulangit/tejo-idstudio/blob/992a6c1/v2/QA.md)

## Live View 2.3

[Metode, bukti fps dan panel diagnostik](https://github.com/garulangit/tejo-idstudio/blob/v2.3-liveview/v2/docs/2.3/LIVEVIEW.md)

- Dari main `30d4b36c48dab7645198f52d2fcf18da3a323400`. Transport JPEG terkontrol di Chromium lokal, 1366 × 768, naik dari 9,11 ke 30,50 fps. Simulator melalui worker hingga gambar selesai dimuat mencapai 27,79 fps. Ambang sintetis 20 fps.
- Job Windows menguji EVF 720 × 960 tanpa kompresi ulang dan 1600 × 1200 menjadi 960 × 720. Tes membandingkan byte JPEG hasil jepret 2400 × 3200 terhadap sumber sintetis. Periksa angka, status dan checksum di Actions pada SHA yang sama dengan paket.
- NOT RUN untuk uji fisik 2.3. Pertahankan resolusi kamera semula. Wajib audit Muse, uji Bos, ACC dan merge oleh pemilik sebelum melanjutkan ke fase 2.4.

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
