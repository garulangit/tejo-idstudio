# TJ ID Studio

Kit pengembangan aplikasi Windows untuk pengambilan pasfoto, ID Card dan ID Board kru Trans Jogja. Target satu laptop, satu kamera Canon EOS R50, satu operator dan proses cetak lokal. Versi aplikasi belum dirilis.

## Mulai di Codex

Pilih repo privat [garulangit/tejo-idstudio](https://github.com/garulangit/tejo-idstudio) dan basis `main`. Untuk pengerjaan pertama, buka sesi cloud baru pada commit kit. Bila UI menyediakan perintah setup gunakan `bash tools/setup-cloud.sh`. Kirim instruksi berikut.

> Baca AGENTS.md dan jalankan MASTER_PROMPT.md sampai seluruh fase yang dapat dikerjakan selesai. Implementasikan aplikasinya, uji, audit, perbaiki dan uji ulang. Lanjutkan dari PROGRESS.md bila ada. Berikan PR atau branch berisi hasil kerja serta bukti tes dan status kandidat Windows. Jangan klaim lulus pengujian fisik tanpa bukti.

1. [Urutan kerja](START_HERE.md) dan [prompt lengkap](MASTER_PROMPT.md)
2. [Spesifikasi produk](docs/01-Produk.md), [kamera](docs/05-Kamera.md) dan [produksi](docs/08-Produksi.md)
3. [Kriteria uji](docs/10-QA.md) dan [panduan Windows](docs/11-Windows.md)
4. [Progres](PROGRESS.md) dan [hasil kerja GitHub Actions](https://github.com/garulangit/tejo-idstudio/actions)

Kit sudah memuat renderer contoh, peta koordinat, tiga PDF kosong, font Poppins, calon skema SQLite, simulasi kamera, workbook kosong dan 600 entri sintetis. Jalankan `.venv/bin/python tools/check_kit.py` untuk menguji fondasi. Hasilnya tidak mewakili tes aplikasi akhir. Hanya hasil build Windows yang telah diuji yang dipasang di laptop studio.

Jangan unggah isi local-only, foto, Excel produksi atau backup ke GitHub. Berikan ke vendor hanya paket cetak yang sudah ditinjau.
