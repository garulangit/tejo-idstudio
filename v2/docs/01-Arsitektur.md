# Keputusan teknis

## Sumber dan batas adopsi

| Sumber | Tujuan |
|---|---|
| [WindowsPhotobooth](https://github.com/samsarastudio/WindowsPhotobooth/tree/7b38cf254f29b728cbf6d5981939db6d116d0a78) | Referensi arsitektur photobooth Windows dan siklus perangkat |
| [work saat kit disiapkan](https://github.com/garulangit/tejo-idstudio/tree/77c44b7e6ef3cb9776e60c4c1d4a77c3c68945da) | Baseline produk lama. Gunakan ujung work saat mulai dan rekam SHA |
| [Referensi v1.1](https://github.com/garulangit/tejo-idstudio/tree/cc00e7f85370c1e1b20bfc65dc329a4808d8960b) | Sumber PDF board revisi, audit dan kalibrasi yang sudah disalin ke kit |

Telusuri native/edsdk-bridge/main.cpp, photobooth-app/electron/main.cjs, photobooth-app/electron/preload.cjs, photobooth-app/src/app/services/camera.service.ts dan package.json pada referensi. Konfirmasi lokasi lewat tree bila berubah. Pelajari batas tanggung jawab UI, main process dan proses kamera, urutan EVF, jepret, callback transfer dan pemulihan. Tulis catatan keputusan singkat tentang pola yang diambil dan risikonya. Pada snapshot acuan tidak ditemukan lisensi umum yang jelas. Implementasikan secara independen dari kontrak di kit dan dokumentasi SDK yang diperoleh secara sah. Jangan menyalin kode, aset UI, SDK, DLL atau EXE pihak ketiga dari repo referensi. Jika internet dibatasi, lanjut dari dokumen ini. Jangan jadikan akses upstream sebagai syarat untuk Manual, Import atau simulator.

## Susunan yang dituju

- Electron Windows x64, Angular standalone, TypeScript strict, CSS/Tailwind lokal. Pilih kombinasi versi stabil yang masih didukung dan kompatibel, pin lockfile. Main process memiliki SQLite, path, dialog, job dan pengelola proses. Renderer sandbox dengan contextIsolation, tanpa Node, CSP ketat, preload menyediakan fungsi spesifik bertipe dan validasi IPC dua arah. Tidak ada API baca path arbitrer, shell command, server LAN, login, CDN, telemetri atau auto-update wajib.
- Satu instance dan lock per proyek. SQLite lokal dengan driver yang cocok ABI Electron, foreign keys, WAL, synchronous FULL, transaksi dan migrasi berversi. Preview gambar dibatasi resolusinya. ExcelJS atau setara serta parser CSV streaming. Proses berat di worker dengan konkurensi terbatas. Pakai Sharp bila diperlukan untuk thumbnail. Jangan decode 600 foto sekaligus.
- Bridge Canon C++ x64 terpisah, CMake, komunikasi stdio. Proses simulasi memakai kontrak sama. Backend foto Manual dan Import tetap mandiri saat bridge tidak tersedia. Lihat 03-Kamera.
- Renderer acuan di renderer/ berisi kode Python, aset dan mapping. Pertahankan geometri dan kualitasnya. Bungkus worker secara lokal dengan runtime sendiri misalnya PyInstaller onedir, atau gunakan implementasi setara yang lulus uji visual. Jangan mengharuskan operator menginstal Python, Node, Docker atau compiler. Tinjau lisensi semua komponen termasuk PyMuPDF dan font sebelum distribusi, dokumentasikan jalur distribusi yang sesuai. Untuk pratinjau dan cetak gunakan transformasi yang sama.
- electron-builder dengan target direktori win-unpacked. Aset native, templates, font dan worker berada di resources yang bisa dibaca proses. Arsipkan seluruh isi folder dengan EXE di tingkat atas. Satu klik setelah ekstrak. NSIS hanya tambahan bila build utama sudah lulus.
- Penyimpanan proyek di folder lokal pilihan pengguna yang dapat ditulis, terpisah dari folder program. Simpan path relatif untuk semua asset internal. Boleh pindah folder proyek lengkap. Jika perangkat berubah, tanyakan ulang folder EOS Utility. Migrasi v1 hanya opsional melalui impor salinan, baca saja, backup dulu, tanpa mengubah asal.
