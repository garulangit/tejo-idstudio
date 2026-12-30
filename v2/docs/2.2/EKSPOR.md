# Tejo Card Studio 2.2.0 · Bukti ekspor

Basis main `971407913f7e779e3a0fc748785b7f35184777bc`. Satu fase fitur di `v2.2-export-checklist`. [Panduan operator](../../README.md) · [Spesifikasi kit awal 2.0](../04-Produksi.md) · [Tes paket](../../test_export.py) · [Tes dialog](../../tools/ui/export.cjs)

## Dampak untuk satu NIK

Pengukuran lokal Linux pada satu foto sintetis 000001 dari sample/Photos. Di 2.1 ZIP memuat 13 berkas dengan ukuran **17.466.531 byte**. Di 2.2 pilihan awal menghasilkan dua berkas dengan ukuran **881.302 byte**, turun 94,95%. PDF depan cocok byte demi byte dengan hasil render. Tidak ada pemanggilan raster pada pilihan bawaan. Ukuran keluaran akan berbeda untuk foto lain. Keluhan 21 MB adalah laporan operator.

Kedua pengukuran memakai desain, crop dan data yang sama. Proyek tes sementara menyiapkan status siap untuk mengisolasi perakitan ZIP. Board memakai pratinjau Oswald berpenanda di Linux. Status ini hanya diatur dalam pengujian. Proyek latihan dalam aplikasi tetap tidak bisa diekspor. Tidak ada perubahan syarat Impact, kamera, aset atau geometri cetak.

| Bawaan · 1366 × 768 | Beberapa jenis dan persetujuan parsial · skala 150% |
|---|---|
| ![Gelap](dark-1366-100-ekspor.png) | ![Gelap parsial](dark-911-150-ekspor-pilihan.png) |
| ![Terang](light-1366-100-ekspor.png) | ![Terang parsial](light-911-150-ekspor-pilihan.png) |

## Daftar isi arsip yang dibuka ulang

Pengujian membuat arsip aktual di direktori sementara, memeriksa CRC, isi, jumlah berkas dan keberadaan petunjuk. Tabel merangkum 18 arsip dari satu pengujian. Dua kasus master belakang PDF berisi berkas yang sama dan ditulis sekali. Metadata PDF dapat menyebabkan selisih beberapa byte. Untuk tiap pilihan tunggal tidak ada subfolder.

| Pilihan | Ukuran dalam byte | Isi lengkap |
|---|---:|---|
| Bawaan | 881.302 | `idcard-Simulasi-000001-Pramudi.pdf`<br>`Cetak.txt` |
| idcard-pdf | 881.298 | `idcard-Simulasi-000001-Pramudi.pdf`<br>`Cetak.txt` |
| idcard-jpg | 306.042 | `idcard-Simulasi-000001-Pramudi.jpg`<br>`Cetak.txt` |
| idcard-png | 499.854 | `idcard-Simulasi-000001-Pramudi.png`<br>`Cetak.txt` |
| idboard-pdf | 4.283.921 | `idboard-Simulasi-000001-Pramudi.pdf`<br>`Cetak.txt` |
| idboard-jpg | 953.320 | `idboard-Simulasi-000001-Pramudi.jpg`<br>`Cetak.txt` |
| idboard-png | 1.661.259 | `idboard-Simulasi-000001-Pramudi.png`<br>`Cetak.txt` |
| belakang-pdf | 913.823 | `master-belakang.pdf`<br>`Cetak.txt` |
| belakang-jpg | 407.868 | `master-belakang.jpg`<br>`Cetak.txt` |
| belakang-png | 606.610 | `master-belakang.png`<br>`Cetak.txt` |
| gabungan-idcard | 880.442 | `gabungan-idcard.pdf`<br>`Cetak.txt` |
| gabungan-idboard | 4.282.256 | `gabungan-idboard.pdf`<br>`Cetak.txt` |
| dupleks | 1.793.203 | `dupleks.pdf`<br>`Cetak.txt` |
| idcard-pdf + idboard-jpg + belakang-pdf | 2.747.996 | `belakang-pdf/master-belakang.pdf`<br>`idcard-pdf/idcard-Simulasi-000001-Pramudi.pdf`<br>`idboard-jpg/idboard-Simulasi-000001-Pramudi.jpg`<br>`Cetak.txt` |
| Semua 12 jenis | 17.467.194 | `belakang-pdf/master-belakang.pdf`<br>`belakang-jpg/master-belakang.jpg`<br>`belakang-png/master-belakang.png`<br>`idcard-pdf/idcard-Simulasi-000001-Pramudi.pdf`<br>`idcard-jpg/idcard-Simulasi-000001-Pramudi.jpg`<br>`idcard-png/idcard-Simulasi-000001-Pramudi.png`<br>`idboard-pdf/idboard-Simulasi-000001-Pramudi.pdf`<br>`idboard-jpg/idboard-Simulasi-000001-Pramudi.jpg`<br>`idboard-png/idboard-Simulasi-000001-Pramudi.png`<br>`gabungan-idcard/gabungan-idcard.pdf`<br>`gabungan-idboard/gabungan-idboard.pdf`<br>`dupleks/dupleks.pdf`<br>`Cetak.txt` |
| idboard-pdf · 2 kru | 8.301.609 | `idboard-Simulasi-000001-Pramudi.pdf`<br>`idboard-Sári-W-000002-Staf-IT.pdf`<br>`Cetak.txt` |
| dupleks · 2 kru | 3.317.560 | `dupleks.pdf`<br>`Cetak.txt` |

## Aturan isi ZIP mulai 2.2

Ketentuan berikut menggantikan penamaan NIK saja pada spesifikasi awal kit. Nama, NIK dan jabatan dapat dibaca penerima. Batasi akses ZIP percetakan.

PDF ID Card depan per kru dipilih saat belum ada preferensi. Setiap format tiap desain adalah satu jenis. Satu pilihan menempatkan seluruh berkas di akar ZIP. Lebih dari satu pilihan memakai satu subfolder untuk tiap jenis. Cetak.txt selalu di akar. PDF siap cetak dipakai apa adanya. JPG dan PNG serta dokumen gabungan dibuat hanya ketika diminta.

Nama per kru mengikuti `idcard-<nama>-<nik>-<jabatan>.<format>` atau `idboard-<nama>-<nik>-<jabatan>.<format>`. Teks selain NIK dinormalisasi ke NFC. Pemisah dan tanda baca menjadi tanda hubung. Nama dan jabatan masing-masing dibatasi 44 karakter dan 80 byte UTF-8 untuk jalur berkas, tanpa mengubah isi desain. Benturan setelah normalisasi dan pelipatan kapital membatalkan seluruh paket.

## Pemeriksaan tambahan

- Semua 4.095 kombinasi pilihan nonkosong dengan dua NIK diuji pada pembentukan daftar nama dan jalur. Tabel di atas menunjukkan kasus yang diuji sampai ZIP fisik. Dupleks memuat dua halaman untuk satu NIK dan empat halaman untuk dua NIK.
- Worker menolak pilihan kosong, duplikat, jenis tidak dikenal, benturan nama, ruang disk yang kurang, perubahan bukti serta penggantian NIK walau jumlah tetap. Berkas tidak dipublikasikan ketika dibatalkan. Manifest NIK dan ID revisi disimpan di luar ZIP. Master belakang saja mempertahankan status ekspor per kru.
- Estimasi PDF memakai ukuran berkas sumber. JPG dan PNG memakai ukuran acuan per desain pada 300 dpi dengan penyesuaian berdasarkan besar PDF. Estimasi dupleks memperhitungkan satu belakang untuk tiap depan. Hasil kompresi, metadata dan penggunaan ulang objek PDF dapat mengubah ukuran akhir.
- Pada uji awal 2.1, tes PDF saja gagal karena aplikasi tetap meraster master belakang. Implementasi baru hanya membuat hasil yang dipilih. Tes awal Esc menemukan fokus tidak kembali pada tombol ekspor setelah permintaan rencana selesai. Fokus kini dipulihkan dan diuji ulang.
- Pengujian UI memakai Chromium, Angular hasil build dan worker Python, dengan pengganti dialog folder OS. Dua tema pada 1366 × 768, 1536 × 864, 1920 × 1080 dan 2560 × 1440 dengan simulasi 100%, 125% dan 150% menghasilkan 48 tangkapan layar. Pemeriksaan mencakup kondisi pilihan awal, perubahan estimasi, semua format, format kosong, persetujuan parsial, Ekspor, Esc, muat ulang dan Batal.

## Reproduksi

Dari v2, aktifkan lingkungan Python yang telah disiapkan sesuai README lalu jalankan perintah ini.

```sh
npm run lint
npm run build
npm test
CHROMIUM=/usr/bin/chromium ALL_SCALES=1 TEJO_SHOTS=/tmp/tejo-ekspor npm run test:export
```

Tidak ada dependensi baru. Lihat anotasi job Windows pada PR untuk hasil aplikasi terkemas dan SHA-256 ZIP portable. Uji cetak fisik, pemindaian QR, validasi perangkat serta keputusan rilis berada di luar bukti pengujian perangkat lunak ini.
