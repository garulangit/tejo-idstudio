# Kamera Live · Cakupan kompatibilitas

**Target perangkat tetap Canon EOS R50 standar.** Kamera Live adalah nama fungsi di aplikasi. Nama model yang terdeteksi berasal dari perangkat. Perubahan label tidak memperluas dukungan USB secara otomatis.

| Jalur | Cakupan dan status |
|---|---|
| Canon EDSDK Windows x64 | Prioritas pertama dalam deteksi otomatis bila pasangan 13.20.10 lolos pemeriksaan. EOS R50 tercantum pada tabel Camera Control di EDSDK_API_EN.pdf §1.3 halaman 16. Impor paket dan pemeriksaan statis lulus. Pemuatan DLL Canon asli di Windows dan pengendalian kamera fisik **NOT RUN**. |
| USB Windows WPD/PTP | Alternatif langsung untuk VID 04A9, PID 330D. Uji protokol sintetis lulus. Probe runner tanpa perangkat mengembalikan NO_DEVICE. Perintah vendor pada driver dan firmware nyata **NOT RUN**. |
| Folder EOS Utility | Pilih Foto Manual lalu Pantau folder EOS. File awal diabaikan, kedatangan terlambat masuk Perlu cek. Uji berkas sintetis lulus. EOS Utility fisik **NOT RUN**. |
| Berkas lokal | Foto Manual membaca JPEG atau PNG. Photo Merge mencocokkan daftar dan folder tanpa presensi. Uji layanan serta antarmuka lulus. |
| Simulator | Hanya proyek latihan. EVF dan foto penuh berbeda, pemotretan ulang serta penyimpanan dua desain diuji. Ekspor percetakan dikunci. |
| Bridge Windows | [Run 733bf3b](https://github.com/garulangit/tejo-idstudio/actions/runs/52506364581) lulus untuk kompilasi, penolakan DLL asing, ABI sintetis, percobaan ulang BUSY, fokus, ISO, baterai, EVF, dua transfer JPEG dan pemulihan setelan. Tidak ada kamera atau runtime Canon asli di runner. |

Canon juga mencantumkan EOS R50V, R100, R8, R10, R7, R1, R3, R5, R5 Mark II, R6 hingga Mark III, R, RP, Ra dan beragam DSLR EOS serta PowerShot. Tabel lengkap pada halaman 16–17 mencatat syarat firmware dan batas pemotretan jarak jauh, termasuk beberapa EOS M. Model-model lain belum diaktifkan sebagai perangkat bridge. Gunakan impor berkas atau pantauan folder jika sesuai.

## Tata kerja dan pemulihan

- Deteksi saat berada di Kamera Live proyek produksi atau Pengaturan, tanpa sesi aktif. Probe tidak membuka sesi pemotretan atau mencatat kehadiran. Uji Live View terpisah menunggu gambar lalu menutup koneksi.
- Pilihan otomatis mendahulukan SDK lalu WPD. Jalur yang dipilih manual tetap dipertahankan. Jangan jalankan EOS Utility bersamaan dengan kendali langsung. Pantauan folder dan impor berkas dipilih operator.
- Saat memilih kru baru, penyambungan otomatis aktif secara bawaan. Tombol Putuskan melepaskan koneksi. Perubahan identitas, backend dan mode dibatasi saat transfer. Bila EVF terputus, aplikasi mencoba kembali pada jalur yang sama dengan jeda 2, 4, lalu 6 detik. Uji transport mensimulasikan putus, sambung ulang, ISO, fokus dan timeout. Hanya satu shutter dikirim.
- Saat transfer gagal, baca kode, periksa kartu dan kamera lalu sambungkan kembali secara eksplisit. Jangan menetapkan foto berdasarkan urutan transfer. Pilih NIK yang sesuai dan cocokkan kedua desain.
- Ikuti [checklist 20 sesi](../03-Kamera.md) dengan kamera fisik, uji lepas USB, baterai dan fokus, pastikan ukuran JPEG Large, retake, stabilitas, riwayat, presensi dan pemulihan setelan. Catat versi firmware, driver serta Windows. Bukti itu diperlukan sebelum menyatakan kompatibilitas lapangan.

[Audit ABI, keamanan dan lisensi](SDK.md)
