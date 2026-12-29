# Mulai dari repo atau salinan lokal

## Untuk Bos

Gunakan repo privat di Codex Cloud. Branch awal main. Tidak perlu unggah ZIP lagi bila file MASTER_PROMPT.md dan renderer/mapping.json terlihat. Satu tugas panjang dapat berjalan selama layanan masih mengeksekusinya. Batas durasi, kuota dan koneksi layanan tetap berlaku. Jangan bergantung pada perubahan sementara yang belum tersimpan ke branch remote.

- Lingkungan pengembangan yang disarankan Linux, Python 3.12, Node 22.12+ atau 24, Git, npm. Perintah setup bila tersedia adalah `bash tools/setup-cloud.sh`. Perintah ini memasang dependensi di .venv dan frontend, lalu memeriksa kit. Jalankan juga untuk menyegarkan cache sesudah lockfile berubah.
- Tidak perlu token Canon, API AI, secrets, Docker maupun database cloud. Sediakan akses registri pip/npm dan unduhan browser saat setup. Bila agen tidak memiliki jaringan setelah setup, gunakan cache, jalankan tes lain dan teruskan bagian khusus Windows ke runner. Jangan memasukkan kunci akun ke prompt.
- Mulai dengan prompt singkat di README. Saat hasil tersedia, periksa bahwa branch atau PR yang ditawarkan berisi perubahan dan menyasar main. Pakai fitur pembuatan PR platform bila tugas belum membuat PR. GitHub Actions membutuhkan perubahan yang sudah tersedia di remote. Periksa tab Actions untuk kandidat. Tidak perlu merge untuk menguji PR internal.
- Jika sesi terhenti, pilih branch hasil paling akhir yang sudah tersimpan. Kirim “Lanjutkan MASTER_PROMPT.md dari checkpoint terakhir di PROGRESS.md. Verifikasi hasil sebelumnya lalu selesaikan semua fase yang tersisa.” Jangan kembali ke main jika PR belum digabung.
- ZIP tambahan untuk pemilik memuat folder local-only yang harus tetap offline. Ekstrak untuk cadangan terpisah. Jangan unggah atau menimpa checkout aktif dengan seluruh isi ZIP.

## Untuk pengembang

Jalankan setup dari root. Shell baru memakai .venv/bin/python secara eksplisit. Untuk pengecekan kit saja gunakan python -m pip install -r requirements-kit.txt dan python tools/check_kit.py. Aplikasi belum dibangun pada snapshot awal. Baca skema dan modul sebelum migrasi.

Struktur yang dituju adalah app/ untuk backend dan shell, frontend/ untuk Vue, renderer/ untuk PDF, tests/ untuk uji otomatis dan windows/ untuk build. Direktori runtime harus di luar source tree. Simulasi JPEG dapat dijalankan dengan python tools/simulate.py --out ../studio-test/Incoming --start 1 --count 3 --mode slow. Gunakan nomor start berbeda untuk setiap rangkaian agar file lama tidak tertimpa. Folder simulasi tidak boleh sama dengan lokasi produksi.
