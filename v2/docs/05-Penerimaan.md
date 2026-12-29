# Matriks uji dan rilis

Buat pengujian otomatis unit, integrasi, end-to-end desktop dan tes paket. Gunakan direktori sementara terpisah dan fixture sintetis. Simpan bukti asli per platform. Lakukan pemeriksaan visual pada aplikasi nyata, termasuk tampilan error, pada skala Windows 100% dan 125%. Catat kondisi yang belum bisa diuji.

| ID | Skenario | Bukti lulus |
|---|---|---|
| T01 | Proyek baru offline, Simpan Format, impor CSV dan XLSX | 600 NIK unik, nol awal utuh, reimpor identik tidak menambah kru |
| T02 | Tanpa master, tambah satu orang, dua nama sama | Identitas tidak terkunci tanpa pilihan tegas, hadir satu kali |
| T03 | Manual lewat picker dan EOS Utility | File lama, terputus, berubah nama, duplikat dan rusak tertangani |
| T04 | Simulasi Live View, tekan tahan Space, retake, Enter dua kali | Satu transfer per perintah dan satu persetujuan aktif. Foto tidak tertukar |
| T05 | Callback terlambat sesudah cancel, pindah mode, cabut USB dan bridge crash | Sesi lama tidak dapat menulis ke orang berikutnya. UI pulih |
| T06 | sample/Merge-3.csv, root sample | Dua path relatif dan satu NIK otomatis, satu persetujuan batch |
| T07 | Merge-600 dengan 600 chart, lalu impor ulang | 600 pasangan tepat, nol duplikat dan nol presensi baru |
| T08 | Proyek terpisah berisi 400 Live simulasi, 150 Import dan 50 Manual | 600 persetujuan unik dan 450 hadir untuk sesi tatap muka |
| T09 | Lanjut hari kedua dan ketiga pada 120, 255 dan 600 | Progres konsisten tanpa preload ulang |
| T10 | Hentikan proses sebelum dan sesudah commit, di tengah transfer, render dan pembuatan ZIP | Pulih idempoten. File parsial tidak lolos sebagai final |
| T11 | Disk penuh, folder read-only, proyek dipindah, dua instance, restore backup | Tidak ada overwrite data. Semua aset yang dirujuk dapat dibaca setelah restore |
| T12 | Nama panjang, glif hilang, EXIF rotasi, crop besar, template rusak, Impact hilang | Tanda review, preview sesuai final dan Board tertahan bila perlu |
| T13 | Path traversal, symlink keluar, CSV formula, numerik NIK, foto sama lintas orang | Baris konflik dikarantina, tidak ada eksekusi input |
| T14 | Paket cetak PDF/JPG/PNG, master belakang, duplex dan revisi ulang | Ukuran, jumlah halaman, urutan, QR, revisi aktif dan allowlist benar |
| T15 | Windows x64 bersih tanpa SDK, tanpa internet, tanpa runtime dev, path berisi spasi | EXE hasil ekstrak bisa dibuka, Manual dan Import bekerja, tutup-buka dan ekspor berhasil |
| T16 | Windows + SDK sah + EOS R50 nyata | Checklist di 03-Kamera dan bukti 20 sesi. Laporkan terpisah dari T04 |
| T17 | Proof fisik dengan font produksi | Ukuran aktual, crop, kontras, nama dan QR diperiksa, keputusan operator dicatat |

Untuk T07 dan T08 verifikasi hubungan hash foto asli terhadap manifest semua orang, jangan hanya mempercayai counter. Uji storage dan antrean untuk 600 pada CI. Bila full render 600 butuh lingkungan berbeda, buat perintah soak test khusus Windows yang menyimpan jumlah berhasil, peak RAM, penggunaan disk, durasi dan kasus gagal. Bedakan tes data, render subset, uji skala penuh dan uji fisik. Tes chart bukan foto wajah.

## Perintah penyiapan dari v2/

Instal requirements-kit.txt dalam venv. Jalankan python -B tools/check_kit.py untuk snapshot awal. Perintah berikut hanya untuk ruang simulasi. Folder harus baru dan terpisah dari data operator.

```sh
python -B tools/simulate.py --out sample/Batch --count 600 --delay 0
python -B tools/simulate.py --out test-inbox --start 601 --count 3 --mode slow
python -B tools/simulate.py --out test-inbox --start 604 --count 2 --mode rename
python -B tools/simulate.py --out test-inbox --start 606 --count 2 --mode broken
python -B tools/simulate.py --out test-inbox --start 608 --count 2 --mode duplicate
```

## Build dan bukti

1. Definisikan perintah nyata di v2/package.json dengan lockfile untuk setup, lint, typecheck, unit, integrasi, E2E, soak dan package:win. Tambahkan skrip PowerShell sekali jalan untuk build lokal dari fresh checkout dengan dan tanpa SDK. Pastikan jalur standar tanpa SDK tetap membuat artefak. Dokumentasikan prasyarat build saja.
2. Buat workflow GitHub Actions khusus v2 untuk pull_request ke work yang menyentuh v2 atau workflow terkait, push ke v2-rebuild dan workflow_dispatch. Gunakan permissions contents read, dependency terkunci, tanpa rahasia untuk CI umum. Job Linux untuk tes portabel dan job Windows x64 untuk native deps, worker, compile aplikasi, simulator dan packaging. Tidak boleh ada SDK proprietary dalam cache, log atau artefak CI. Jangan jalankan kode PR di runner lokal kamera.
3. Verifikasi isi win-unpacked dan ekstraksi ZIP ke folder baru. Jalankan smoke test packaged app dengan timeout, exit code dan direktori proyek sementara. Periksa tidak ada kebocoran file proyek, file SDK atau dependensi dev. Buat TJ-ID-Studio-v2-win-x64-portable.zip, hash SHA-256 dan laporan QA. Unggah sebagai artefak Actions dengan nama jelas. Catat apakah build menyertakan bridge Canon, apakah runtime tersedia, dan status tanda tangan. Jangan menyuruh mematikan proteksi Windows.
4. README harus menjelaskan GitHub Actions → run hijau → Artifacts → ekstrak arsip sampai TJ ID Studio.exe terlihat → jalankan dari folder lengkap. Bila packaging terhalang, berikan perintah build teruji sejauh mungkin, pesan error dan item tersisa. Hindari klaim file tersedia sebelum ada bukti.
5. Setelah setiap fase, catat PASS, FAIL, BLOCKED atau NOT RUN untuk setiap pengujian. Jalankan ulang seluruh suite relevan setelah perbaikan. Catat hash dasar, hash build, status perangkat, sisa risiko dan lokasi bukti di v2/QA.md. Jangan menggabungkan PASS kit dengan PASS aplikasi. Rilis kandidat terbatas boleh dipakai untuk uji Manual dan Import setelah bukti tersedia. Status produksi Canon mensyaratkan T16. Produksi cetak mensyaratkan T17.
