# Pengalaman operator

## Awal

Di layar awal tampilkan Lanjutkan Proyek Terakhir beserta waktu simpan, jumlah selesai dan sisa, Buka Proyek, Buat Proyek serta Unduh Format. Untuk proyek baru minta nama, folder dan preset ID Card + ID Board revisi 1.1. Sediakan dua pasang format XLSX / CSV dari formats/ sejak awal dan dari menu impor. Unduhan berarti Save As lokal. Tawarkan Muat Data Kru atau Lewati. Tanpa master, operator bisa menambah satu orang langsung dari kolom pencarian atau mengimpor data beserta foto.

## Sesi kru

Kru menyebut nama atau NIK, difoto, lalu pulang. Presensi tidak memerlukan layar terpisah. Satu laptop, satu operator.

1. Fokus di Cari nama atau NIK. Cocokkan NIK utuh lebih dahulu. Jika nama sama tampilkan NIK, jabatan, operator dan divisi. Enter memilih hasil tegas atau pilihan eksplisit. Tampilkan NIK aktif besar dan status foto sebelumnya. Catat hadir sekali ketika sesi tatap muka diaktifkan. Catat batal terpisah. Entri impor massal tidak boleh menciptakan presensi fiktif.
2. Tab tetap terlihat dalam satu Studio. Ingat preferensi terakhir yang tersedia. Pindah mode saat ada transfer memerlukan penyelesaian atau pembatalan yang aman.
3. Manual memakai tombol Pilih Foto untuk JPEG/PNG atau Pantau Folder JPEG EOS Utility. Live View menampilkan EVF Canon, panduan framing dan tombol Jepret. Space hanya memotret saat fokus studio Live View dan kamera siap. Setelah kandidat muncul Space dapat memotret ulang. Panah memilih kandidat, tanpa menghapus foto lama. Tombol Ulangi, Simpan & Berikutnya, Batal juga tersedia.
4. Tampilkan kedua pratinjau hasil jadi untuk orang aktif. Operator bisa zoom, geser, putar dan reset crop per desain. Enter menyetujui sekali jika kandidat dan kedua preview sudah sinkron. Jangan menangkap shortcut di input, dialog, IME, saat tombol ditahan atau sedang transfer. Enter pemilihan orang tidak boleh sekaligus mengesahkan foto.
5. Simpan identitas, versi foto dan pengaturan crop secara tahan gangguan lalu beri tanda Tersimpan dan pindahkan fokus ke pencarian. Render resolusi cetak masuk antrean di latar. Jangan paksa tunggu ekspor setiap orang. Tampilkan perbedaan Foto tersimpan, Perlu tinjau, Siap cetak dan Gagal. Status progres dihitung dari NIK unik.
6. Hasil duplikat menunjukkan foto terakhir dan opsi Ambil ulang dengan persetujuan eksplisit. Simpan histori revisi. Nama atau jabatan berubah memicu render ulang tanpa mengambil foto lagi.

## Impor dan Photo Merge

| Kolom | Aturan |
|---|---|
| NIK | Wajib teks unik dalam proyek. Pertahankan 000001 persis, tanpa awalan ID |
| Nama | Wajib, data lengkap |
| Jabatan | Wajib, dipakai di kedua desain. Terima alias Posisi dengan pemetaan eksplisit |
| Operator | Wajib, contoh AMI. Boleh isi nilai default terkonfirmasi untuk kolom yang tidak tersedia |
| Divisi | Opsional, untuk filter |
| Nama Cetak | Opsional, menggantikan Nama hanya saat merender |
| PhotoPath | Khusus Photo Merge. Path ke file foto atau kosong untuk pencocokan NIK |

XLSX sheet Karyawan baris pertama header, lewati baris kosong. CSV UTF-8 dengan atau tanpa BOM, dukung koma dan titik koma, quoted fields, CRLF. Tolak formula dan NIK numerik yang berisiko kehilangan nol, beri pesan berisi baris dan cara koreksi. Jangan konversi lewat float atau menebak panjang NIK. Lindungi CSV laporan dari formula spreadsheet. Tidak ada batas 600 hanya karena template memiliki 600 baris terformat.

Alur Import adalah pilih CSV/XLSX, pilih root foto lokal, periksa tabel otomatis, satu tombol Proses Semua Valid. Cukup satu persetujuan untuk seluruh baris valid. Tampilkan thumbnail dan ringkasan sebelum proses. Izinkan master baru langsung dari file merge. Saat master sudah ada, cocokkan dengan NIK dan tahan konflik nama atau jabatan sampai operator memilih. Boleh memakai NIK dan PhotoPath saja jika master lengkap sudah dimuat.

- Terima Photos/IMG_8241.JPG dan path absolut Windows seperti D:\\FotoKru\\Hari 2\\IMG_1710.JPG di bawah folder yang diizinkan. Cocokkan path kanonis, cegah traversal, symlink/junction keluar, UNC dan URL. Bila PhotoPath kosong cari basename NIK tepat di root beserta subfoldernya. Abaikan kapitalisasi ekstensi JPG/JPEG/PNG. Jika path eksplisit salah, tampilkan gagal tanpa menebak pengganti.
- Jangan gunakan urutan, kemiripan nama atau pengenalan wajah. Dua kandidat dengan basename sama, file rusak, NIK dobel di batch, foto identik lintas NIK, teks terlalu panjang dan konflik revisi harus ditinjau. Isolasi semua pihak yang berkonflik. Tampilkan status dan alasan tiap baris serta unduh daftar koreksi. Reimpor file identik tidak menciptakan output ganda.
- Salin foto ke proyek dengan checksum, tanpa rename atau mengubah sumber. Dapat dijeda, dilanjutkan dan gagal per baris. Uji contoh sample/Merge-3.csv dengan root sample. Baris terakhir sengaja kosong untuk menguji pencocokan NIK. Untuk Merge-600.csv, buat sample/Batch terlebih dulu dengan tools/simulate.py. Abaikan seluruh output tes saat commit.

Gunakan UI hijau tua, putih dan kuning khas TJ, fokus terlihat, label status dengan teks. Optimalkan 1366×768 skala 100% dan 125%. Prioritaskan foto besar, identitas, desain kembar dan kontrol singkat. Navigasi cukup Studio, Kru, Produksi dan Pengaturan. Tanpa antrean presensi wajib, layar kedua, dekorasi photobooth, hitung mundur wajib atau pengenalan wajah.
