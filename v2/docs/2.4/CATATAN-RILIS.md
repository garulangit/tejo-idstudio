# Tejo Card Studio 2.4.0 · Windows x64

**Paket evaluasi internal** dari `main` pada `047fd95d4e69706950154ecfde40b64642eead78` (PR #5). Uji lapangan versi 2.4 menunggu Bos. Lihat [panduan operator](../../README.md), [lembar uji lapangan](LAPANGAN.md) dan [QA](../../QA.md).

## Perubahan yang perlu diketahui operator

- **Cetak dupleks dan PDF gabungan.** Saat menggabungkan halaman, pustaka PDF menghilangkan pengaturan transparansi CMYK templat. Ini dapat mengubah warna tampilan dibanding sumber. Versi ini mempertahankan pengaturan tersebut dengan referensi profil dari dokumen tujuan. PDF per kru, master belakang dan QR bawaan tetap utuh. Buat ulang PDF gabungan dari salinan proyek bila ingin menguji hasil perbaikan. Periksa satu proof fisik sebelum mencetak banyak.
- **Bukti sesi.** Pengujian baru mencocokkan sepuluh JPEG simulator dengan NIK, sesi, revisi dan dua hasil render per orang setelah proyek dibuka ulang. Tes lain memeriksa batas percobaan sambung ulang, kegagalan transfer, tampilan persentase baterai yang dikirim perangkat dan galat kartu.
- **Paket offline.** Lembar uji, catatan ini, contoh layar dan panduan operator disertakan di dalam ZIP. Paket evaluasi tidak menyertakan EDSDK, Impact atau tanda tangan kode. Tidak ada dependensi baru. Jalur jepret dan transfer tidak berubah.

## Alur yang tetap tersedia

- **Ekspor pilihan sejak 2.2.** Pada Produksi, pilih cakupan dan centang jenis hasil yang diperlukan. Bawaan PDF ID Card depan per kru dan Cetak.txt. Tersedia 12 pilihan dengan estimasi ukuran. Aplikasi mengingat pilihan setelah ekspor berhasil. Dokumen gabungan dupleks bergantian antara kartu depan dan master belakang.
- **Live View sejak 2.3.** Sebelum memilih NIK, gunakan Uji Live View untuk mencatat fps dan ukuran JPEG pratinjau. Pertahankan resolusi jepret semula. Hanya pratinjau yang lebih lebar dari 960 piksel diperkecil. Jika transfer gagal, periksa NIK dan kandidat sebelum mencoba kembali. Jangan menggunakan cuplikan layar sebagai pasfoto.

## Bukti tampilan 2.4.0

Tangkapan lokal aplikasi Angular dengan data sintetis dan skala Chromium. Angka besar pada pola TES adalah nomor pola. Gunakan NIK di bilah identitas dan kartu untuk mengecek orang yang dipilih.

| Layar dan skala | Tema gelap | Tema terang |
|---|---|---|
| Proyek · 100% | [Gelap](dark-1366-100-proyek.png) | [Terang](light-1366-100-proyek.png) |
| Diagnostik simulator · 100% | [Gelap](dark-1366-100-diagnostik.png) | [Terang](light-1366-100-diagnostik.png) |
| Tinjau kandidat · 125% | [Gelap](dark-1093-125-tinjau.png) | [Terang](light-1093-125-tinjau.png) |
| Pilihan ZIP · 150% | [Gelap](dark-911-150-ekspor-pilihan.png) | [Terang](light-911-150-ekspor-pilihan.png) |

## Pemasangan dan pemeriksaan

Gunakan artifact `TJ-ID-Studio-v2.4-win-x64-portable` dari run PR yang lulus. Cocokkan SHA-256 ZIP bagian dalam dengan SHA256SUMS.txt pada unduhan yang sama. Ekstrak seluruh folder ke lokasi baru. Cadangkan proyek, buka salinan dan cocokkan versi di Tentang. Simpan aplikasi serta proyek lama secara terpisah agar dapat kembali ke versi lama tanpa menimpa data.

**Belum diputuskan oleh Bos** — izin adaptasi logo Trans Jogja dan penerimaan EXE unsigned atau keharusan signing. Hasil fisik dicatat pada [LAPANGAN.md](LAPANGAN.md).
