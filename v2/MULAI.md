# Tejo Card Studio 2.5.0 · Pengujian internal

[Panduan koreksi dan migrasi](docs/2.5/CATATAN-RILIS.md) · [Uji lapangan](docs/2.5/LAPANGAN.md). Bukti versi terdahulu di bawah ini bersifat historis.

# TJ ID Studio 2.0 • Kit pengembangan

Buka Codex pada garulangit/tejo-idstudio dengan basis work. Lampirkan ZIP ini dan kirim isi PERINTAH.txt. Jika unggahan ZIP tidak tersedia, tempatkan folder v2/ hasil ekstraksi di root checkout kerja dan kirim perintah yang sama. Versi desktop lama tetap terpisah.

## Isi

- MASTER_PROMPT.md mengarahkan pembuatan aplikasi, pengujian dan serah terima. docs/ memuat spesifikasi, referensi repo dan kriteria penerimaan.
- formats/ berisi dua format kosong, masing-masing tersedia dalam Excel dan CSV. Pakai Master-Karyawan untuk preload, Photo-Merge untuk daftar kru beserta lokasi foto. Gunakan XLSX bila mengedit di Excel agar nol awal NIK tetap utuh.
- sample/ berisi data simulasi 600 orang, dua skenario merge, tiga gambar uji dan pratinjau kualitas layar. Merge-600 memerlukan generator di docs/05-Penerimaan.md. Tidak ada foto karyawan asli.
- renderer/ memuat tiga PDF kosong, mapping, font terbuka beserta lisensinya dan renderer acuan Python. Board v1.1 memakai Impact lokal untuk produksi. Gambar contoh Board memakai Oswald bertanda.
- contracts/ dan tools/ berisi tipe protokol kamera, generator JPEG serta pengujian integritas dan render. KIT.sha256 mencakup file awal selain manifest itu sendiri.

ZIP ini adalah bahan kerja Codex. Aplikasi EXE, bridge native hasil kompilasi, komponen Canon EDSDK dan font Impact tidak disertakan. Tidak perlu mengirim foto asli untuk pengembangan. Artefak aplikasi portable dihasilkan terpisah setelah build Windows berhasil.
