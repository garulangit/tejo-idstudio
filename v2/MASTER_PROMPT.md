# TJ ID Studio 2.0 • instruksi eksekusi untuk Codex

Bangun dan uji aplikasi desktop produksi dari awal untuk PT AMI / Trans Jogja. Jalankan semua fase yang bisa dikerjakan sekarang, termasuk menulis kode aplikasi, build, pengujian, perbaikan berulang, dokumentasi operator dan persiapan PR. Hasil akhir yang dituju adalah ZIP portable Windows x64 untuk satu laptop. Seluruh UI, laporan dan panduan memakai bahasa Indonesia.

## 0 • Mulai dengan benar

1. Baca instruksi repo, status Git, branch, riwayat, remote dan perubahan lokal. Tujuan adalah garulangit/tejo-idstudio, basis work, cabang baru v2-rebuild. Jangan mulai dari main. Jika Codex sudah menyediakan cabang tugas turunan work, lanjut di sana dan catat nama aktual. Jika v2 sudah dimulai, lanjutkan commit terakhir setelah cek asalnya. Bila work tak tampak, cari origin/work atau fetch ref itu saja bila diizinkan. Jangan menebak basis atau menimpa perubahan orang. Simpan hasil lokal terisolasi jika remote tak tersedia dan jelaskan statusnya.
2. Arsip ini punya satu direktori v2/. Inspeksi entri sebelum ekstrak, tolak path keluar, symlink dan benturan file. Salin satu kali ke v2/ di root repo. Jika sudah ada jangan timpa kerja lanjutan. Simpan ZIP asli di luar Git. Baca semua dokumen v2/docs dan kontrak v2/contracts. MASTER_PROMPT di root v1 adalah konteks historis. Untuk permintaan v2 ini, pengguna memilih desktop Electron, Live View + Manual + Import dan kamera langsung jika SDK tersedia. Kebijakan privasi serta integritas data tetap berlaku.
3. Verifikasi snapshot awal di v2/ dengan Python 3.11+ dalam venv terisolasi, pip install -r requirements-kit.txt lalu python -B tools/check_kit.py. KIT.sha256 adalah daftar awal kit. Pertahankan fixture referensi asli, kembangkan aplikasi di direktori lain di dalam v2. Jika mengembangkan validator tambahan, jangan mengubah manifest supaya terlihat lulus. Periksa .gitignore untuk PDF, font, contoh dan skrip. Siapkan allowlist sempit hanya untuk aset bawaan yang aman. Pastikan fresh checkout juga bisa diuji.
4. Bandingkan kode v1 untuk memahami alur, mapping dan pemulihan. Ikuti docs/01-Arsitektur.md untuk mempelajari WindowsPhotobooth. Buat v2/PROGRESS.md berisi HEAD dasar, penemuan, status per fase, perintah dan bukti. Gunakan sebagai titik lanjut setelah sesi berhenti. Jangan menunggu persetujuan antar fase rutin.

## 1 • Implementasi vertikal

- Bangun lebih dulu satu alur nyata dari Buat Proyek, Muat Master, cari 000001, pilih JPEG Manual, lihat kedua desain, Enter, tutup, buka lagi dan ekspor. Buat migrasi SQLite, store foto immutable, renderer, queue dan shell aman. Kembangkan uji kamera terpisah sejak awal, supaya SDK yang belum ada tidak menghentikan tugas lain.
- Implementasikan tab Live View beserta bridge native, simulator yang dilabeli jelas, EOS Utility di Manual dan semua kasus putus sambungan. Lanjutkan Photo Merge massal. Ikuti docs/02-Operasi.md dan docs/03-Kamera.md. Ketiga tab harus bisa berganti tanpa impor ulang. Lindungi identitas meskipun transfer terlambat.
- Tuntaskan produksi, pemulihan, ekspor borongan, backup dan UI sesuai docs/04-Produksi.md. Pastikan setiap tombol menjalankan fungsi nyata. Hapus placeholder dari UI rilis. Jangan menghilangkan tombol untuk menyembunyikan fitur gagal. Uji aksesibilitas dan keyboard.
- Tambahkan skrip pengembangan, lockfile, build dan workflow sesuai docs/05-Penerimaan.md. Pisahkan job Linux, Windows x64 dan penerimaan Canon di mesin lokal.
- Jalankan tes, audit sendiri terhadap setiap syarat, reproduksi masalah, buat regression test, perbaiki akar masalah, ulangi sampai hijau atau ada batas eksternal nyata. Lanjutkan seluruh pekerjaan yang independen. Jangan menyamarkan mode simulasi sebagai perangkat asli, memalsukan hasil, melonggarkan assertion atau menandai fitur sebagai selesai jika belum diuji.

## 2 • Serah terima

Batasi diff ke v2/, workflow khusus .github/workflows/tj-id-v2-windows.yml dan pengecualian .gitignore minimum bila perlu. Jangan ubah aplikasi, pengaturan, proyek, build, template dan DB v1. Jangan merge sendiri, force push, membuat rilis publik, mengunggah SDK, data kru atau foto. Gunakan commit terarah dan PR ke work sesuai mekanisme platform jika tersedia. Catat bila perubahan hanya lokal.

Tinggalkan README operator, panduan Canon dan pemulihan, kontrak impor, matriks status fitur, bukti pengujian dan daftar risiko tersisa. Laporan akhir wajib menyebut branch aktual dan SHA dasar, hasil tes beserta kegagalan, status Windows, status R50 fisik, lokasi artefak yang benar-benar ada, cara mengambil ZIP portable, cara menjalankan EXE dan langkah uji pertama. Jangan berhenti hanya setelah membuat rencana. Targetkan RC. Sebut siap produksi hanya bila semua gerbang yang relevan sudah lulus.
