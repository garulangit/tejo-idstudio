# QA • TJ ID Studio 2.0

Basis work 77c44b7e6ef3cb9776e60c4c1d4a77c3c68945da, cabang v2-rebuild. [PR 2](https://github.com/garulangit/tejo-idstudio/pull/2). Kandidat uji, belum diterima untuk produksi.

## Bukti lokal

- PASS kit awal dan manifest hasil git archive. Dua pasang format, 600 baris, tiga PDF, Board 1.1, tujuh halaman uji dan raster 300 dpi. Ini pemeriksaan kit.
- PASS regresi v1 Linux. Python 32 tes dan satu peringatan, Vue 2 tes serta build. Tidak ada sumber aplikasi v1 yang diubah.
- PASS aplikasi v2 Linux Python 3.12.14. 22 tes unittest, Ruff, npm ci pada salinan bersih dan ngc + Angular Linker + esbuild. Pengujian struktur arsip menggunakan PDF kosong di ruang sementara. Tidak mengesahkan Impact atau kualitas cetak.
- PASS uji antarmuka Chromium 1093 × 614, UI Angular dibundel dan worker nyata, pemilih berkas diganti input sintetis. Proyek Demo, master CSV 3 orang, 000001, JPEG manual, dua pratinjau 521/473 ppi, Enter dan progres 1/3. Electron Linux terhalang konfigurasi sandbox. Tidak mengubah pengaturan keamanan.
- PASS python soak.py, pemeriksaan checksum semua sumber dan salinan, tutup serta buka pada 120, 255, 600, impor ulang 600. Nol presensi, 600 revisi. Durasi lokal awal 90,18 detik. PASS python mixed.py pada lapisan layanan, 400 JPEG dari proses simulator, 150 Photo Merge, 50 JPEG langsung, 600 hash dan 450 hadir. Kedua tes data terpisah dari render_soak.py yang memeriksa 600 pasang PDF simulasi di CI.

## Matriks penerimaan

| ID | Bukti dan batas |
|---|---|
| T01 | PASS penyalinan format, NIK teks XLSX 600, CSV merge dan impor ulang. Dialog Windows belum diuji manual |
| T02 | PASS presensi unik dan pembatalan di layanan. NOT RUN dua nama identik lewat UI |
| T03 | PASS picker sintetis, baseline, inbox JPEG dan transfer lintas sesi. NOT RUN EOS Utility nyata |
| T04 | PASS subprocess simulator, token preview kedaluwarsa, Spasi ditahan, pengambilan ulang, panah dan Enter di Chromium 1366 × 768. NOT RUN penahanan tombol di Windows |
| T05 | PASS pesan cacat, batas ukuran, timeout, sesi salah dan crash simulator. NOT RUN cabut USB |
| T06–T07 | PASS Merge-3 dan Merge-600 termasuk pencocokan NIK dan hash |
| T08 | PASS lapisan transfer dan penyimpanan. NOT RUN 600 sesi UI lengkap |
| T09 | PASS buka ulang dan jumlah. NOT RUN pemadaman pada 255 |
| T10 | PASS penghentian paksa sebelum dan setelah persetujuan serta pemulihan status merender. NOT RUN interupsi fisik saat ZIP atau transfer |
| T11 | PASS kunci proyek, restore, cadangan rusak dan kegagalan tulis terinjeksi. NOT RUN perangkat disk penuh nyata |
| T12 | PASS rotasi, dua desain dan Board tertahan di Linux. NOT RUN proof visual lengkap |
| T13 | PASS traversal, NIK numerik, formula, hash sama lintas identitas. NOT RUN junction Windows |
| T14 | PASS susunan arsip uji, dupleks, belakang identik dan pembatalan. NOT RUN produksi skala penuh |
| T15 | Pengujian otomatis pada runner terpisah dari penerimaan laptop Windows bersih, offline, 100% dan 125% |
| T16 | BLOCKED R50 dan EDSDK resmi belum tersedia. Bridge x64 dikompilasi di Windows. Kedua jalur belum diuji dengan perangkat fisik |
| T17 | BLOCKED proof cetak, Impact berlisensi, arah bolak-balik dan QR fisik belum diperiksa |

## Risiko operasional

Transfer EOS masuk kotak tinjau tanpa atribusi otomatis. Pemantauan memakai peristiwa folder dan pemindaian berkala. Gunakan satu kamera, satu operator, satu proyek. Sambungkan kembali secara manual setelah galat. Baterai hanya tampil bila SDK melaporkan persentase. Hubungkan satu kamera. Dilarang menganggap keberhasilan simulator sebagai bukti kompatibilitas R50. Periksa data sebelum ekspor. Render serial dan pemrosesan XLSX dapat menunda operasi berikutnya. Simpan beberapa cadangan di media lain. Jangan membuka folder proyek yang tidak tepercaya. Versi ini tidak memberikan enkripsi data sendiri. Tidak ada tanda tangan digital atau izin distribusi SDK dalam build CI.

## Bukti Windows

[Run 52476309313](https://github.com/garulangit/tejo-idstudio/actions/runs/52476309313) pada 89e2664 PASS Linux dan Windows 2022 x64. SHA-256 ZIP bagian dalam 325FE6B903BFE36695A9A502EA5986F77D735A7C900BD2AA09A5EE447FAFEAD7. Smoke terkemas membuka EXE dari folder dengan spasi, memeriksa empat format di UI, membuat proyek uji, mengambil JPEG melalui simulator, membuat dua preview, menyimpan, merender dan membuka kembali. Build berikutnya memiliki hash sendiri di SHA256SUMS.txt dan anotasi Actions.


## Kamera langsung

- PASS [kompilasi awal bridge Windows x64](https://github.com/garulangit/tejo-idstudio/actions/runs/52481885063) dan smoke desktop. Referensi [WindowsPhotobooth](https://github.com/samsarastudio/WindowsPhotobooth) untuk pemisahan proses, EVF dan transfer foto. Protokol USB diperiksa terhadap [libgphoto2](https://github.com/gphoto/libgphoto2/tree/303aa8e/camlibs/ptp2). Implementasi mandiri tanpa DLL pihak lain dari repo referensi.
- PASS Linux C++20 dengan transport sintetis. Memeriksa mode remote, frame EVF, transfer JPEG bertahap, jalur baca cadangan tanpa jepret kedua, RAW, kamera sibuk, data rusak dan sesi lama.
- PASS 4 tes Python tambahan untuk pemindahan daftar kru, isolasi simulator, uji koneksi tanpa presensi dan frame lama. PASS Chromium dengan worker Linux dan jembatan UI uji. Daftar kru disalin, pilihan USB tampil dan ketiadaan bridge dilaporkan.
- Pada setiap build Windows, check_bridge.py menyalin bridge.exe dari hasil ekstraksi ZIP ke direktori sementara, memeriksa deteksi perangkat WPD dan penolakan EDSDK yang tidak terpasang. DLL uji buatan sendiri hanya digunakan di direktori sementara untuk memeriksa pemuatan fungsi, preview, unduhan dua JPEG, ambil ulang dan pemulihan setelan. Build gagal bila pemeriksaan tidak lulus. Hasil probe dan hash ada pada anotasi build Actions. Tes kontrak ini tidak memvalidasi ABI terhadap SDK Canon resmi.
- NOT RUN perangkat EOS R50, dukungan perintah vendor oleh driver WPD, fokus lensa, ketahanan kabel dan pengujian SDK resmi. Persyaratan penerimaan T16 tetap berlaku.
