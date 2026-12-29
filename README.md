# TJ ID Studio 2.0

**[Unduh ZIP portable Windows x64](https://github.com/garulangit/tejo-idstudio/releases/latest/download/TJ-ID-Studio-v2-win-x64-portable.zip)** · [Panduan instalasi dan Canon EOS R50](v2/README.md) · [QA](v2/QA.md) · [Rilis dan checksum](https://github.com/garulangit/tejo-idstudio/releases/latest)

Ekstrak seluruh ZIP dan jalankan **TJ ID Studio.exe**. Unduhan dari Releases bisa langsung diekstrak satu kali. Untuk proyek latihan lama, pilih **Buat proyek kamera asli** agar daftar kru disalin ke proyek terpisah.

Pengembangan versi utama berlangsung di [v2](v2/). Gunakan [workflow v2](.github/workflows/tj-id-v2-windows.yml) untuk build Windows. Paket evaluasi internal ini belum ditandatangani. Live View dan jepret langsung masih memerlukan verifikasi pada EOS R50 fisik.

---

# Arsip versi 1.0

Aplikasi lokal berbahasa Indonesia untuk presensi dan pembuatan kartu serta ID Board kru Trans Jogja. Satu laptop, satu sesi kamera, transfer JPEG dari Canon EOS Utility. SQLite dan arsip berada di folder kegiatan. Tidak memerlukan akun, API eksternal atau server LAN.

## Windows

Ambil paket dari [Actions](https://github.com/garulangit/tejo-idstudio/actions/workflows/windows.yml) hanya bila job berhasil dan SHA sumber sesuai. Cocokkan SHA256SUMS.txt. Gunakan installer per pengguna atau ekstrak seluruh portable. Jalankan TJ-ID-Studio.exe. [Panduan instalasi](docs/Panduan-Instalasi.md) dan [panduan operator](docs/Panduan-Operator.md) juga dibangun sebagai PDF.

Mulai dengan **Simulasi** dan workbook Dummy_600_Karyawan.xlsx dari sumber. Di fase produksi gunakan master kosong, Impact reguler berlisensi, dan penerbit AMI. Arahkan EOS Utility ke Incoming pada Pengaturan. Aplikasi tidak mengontrol shutter. Cadangkan ke disk terpisah dan uji restore. Hanya Cetak.zip yang boleh dikirim ke vendor setelah proof. ZIP simulasi bertanda terpisah di QA.

## Pengembangan dan uji

Python 3.12 x64 dan Node 22.12+ atau 24. Dari root Linux jalankan

```sh
bash tools/setup-cloud.sh
npm --prefix frontend run build
.venv/bin/python app/main.py --self-test
.venv/bin/python app/main.py --headless --data ../studio-lokal
```

Gunakan alamat sesi yang dicetak di browser lokal dan jangan bagikan token. Opsi --backup menerima direktori cadangan lain. Hentikan proses sebelum membuka ulang. Semua perubahan frontend perlu build ulang. Untuk uji independen jalankan

```sh
.venv/bin/python tools/check_kit.py
.venv/bin/ruff check app tests tools/acceptance.py windows/guides.py
.venv/bin/python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run test:e2e
.venv/bin/python tools/acceptance.py --synthetic 600 --full-backup --out ../hasil-qa
```

Pemeriksa acceptance menjalankan ulang pytest dan Playwright, menguji batch sintetis, dan menulis summary.json. Siapkan sedikitnya 22 GB bebas di volume sementara. Tidak ada berkas karyawan asli dalam tes. Gunakan tools/simulate.py hanya di Incoming kegiatan uji.

## Build dan penerimaan

Di Windows pasang dependensi dari requirements-dev.txt dalam .venv dan Inno Setup 6 terbaru. Jalankan BUILD_WINDOWS.bat untuk kedua paket atau BUILD_INSTALLER.bat / BUILD_PORTABLE.bat. RUN_DIAGNOSTICS.bat memeriksa lingkungan. Workflow PR internal ke main atau pemicu manual membangun paket lewat windows/build.ps1. Smoke instalasi dan uninstall otomatis dibatasi pada runner GitHub-hosted. Belum ada persetujuan rilis resmi.

- [Checkpoint](PROGRESS.md) dan [laporan pengujian](QA_REPORT.md)
- [Kriteria T01–T12 dan bukti per commit](docs/10-QA.md)
- [Ketentuan dependensi](docs/Lisensi.md)
- [Kit acuan dan instruksi](START_HERE.md)

Pertahankan semua JPEG, database, cadangan, bukti internal dan folder local-only di luar Git. Periksa T10–T12 di Windows bersih, dengan R50 dan proof fisik. Penerbitan tetap keputusan pemilik.
