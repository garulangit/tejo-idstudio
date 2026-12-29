# Tejo Card Studio 2.1.0 · Verifikasi paket Windows x64

Kandidat evaluasi internal. Periksa SHA-256 ZIP bagian dalam terhadap SHA256SUMS.txt dari unduhan Actions yang sama. Cocokkan juga dengan anotasi job Windows. Lihat QA.txt untuk hasil smoke paket tersebut dan icon.png untuk ikon EXE yang diekstrak.

[Hasil pengujian dan 48 tangkapan layar](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/QA.md) · [Desain dan asal logo](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/2.1/DESIGN.md) · [Riwayat QA 2.0](https://github.com/garulangit/tejo-idstudio/blob/992a6c1/v2/QA.md)

## Ruang lingkup

- Basis main `18775a7cbb51e180617e401069b14ebd06076ec0`. Kit, build Angular, 25 tes Python, preferensi proyek lama, Playwright empat viewport dan pemulihan proyek sintetis lulus. Render 600 pasang simulasi dan checksum lulus. Uji produksi 600 orang dengan foto asli belum dilakukan.
- [Build antara 5164f43](https://github.com/garulangit/tejo-idstudio/actions/runs/52499479026) lulus pemeriksaan Windows Server 2022, ikon, metadata, ekstraksi, peluncuran, simulator, render, buka ulang, unduh ulang dari Actions dan uji EXE kembali. SHA-256 **khusus build antara** `807FEE65ED1701A5614035B15CC79BA87928A9CE30C5F9E940DDFFC4A0C1E216`. Gunakan checksum yang menyertai paket Anda untuk build berikutnya.
- USB probe tanpa perangkat menghasilkan NO_DEVICE. Transport PTP sintetis serta ABI, EVF, JPEG, ambil ulang dan pemulihan setelan dengan DLL sintetis diuji terpisah. Paket standar menyertakan bridge, tanpa SDK Canon, DLL uji atau Impact. Aplikasi belum ditandatangani. Logo bersifat sementara sampai izin merek dikonfirmasi.

## Sebelum layanan nyata

1. Uji laptop Windows bersih secara offline, skala 100% dan 125%, keyboard, pembaca layar, pemilih berkas, resize dan penutupan saat transfer. Pakai cadangan terpisah dan data sintetis. Periksa folder hasil, presensi dan NIK setelah memulihkan.
2. Uji EOS R50, kabel USB, driver WPD, EOS Utility secara terpisah dan EDSDK resmi bila tersedia. Ikuti [20 sesi dan pemulihan](https://github.com/garulangit/tejo-idstudio/blob/v2.1-ui-ux/v2/docs/03-Kamera.md). Perangkat fisik dan SDK resmi belum diuji.
3. Verifikasi Impact reguler berlisensi, kualitas wajah, ukuran, cetak bolak-balik dan QR pada mesin tujuan. Setujui hasil fisik sebelum batch produksi. Batasi akses ke folder proyek dan cadangan karena aplikasi tidak mengenkripsi data sendiri.
