# Tejo Card Studio 2.6.0 · Uji internal

## Proyek lama
Tutup aplikasi lama dan simpan salinan utuh di disk terpisah. Buka salinan dari Proyek. Periksa lokasi dan jumlah sebelum membuat folder kerja -v2.6. Sumber 2.4 atau 2.5 dan cadangan di folder induk tetap terpisah. Jangan membuka skema 4 dengan versi lama. Verifikasi foto dan NIK. Preset asli tetap aktif sampai Anda menerapkan versi. Untuk koreksi lihat panduan 2.5.

## Desain
Di Template pilih Duplikat preset 2.4 untuk mempertahankan desain lama dengan UUID atau Buat desain untuk memulai dari halaman kosong. Setiap sisi memiliki ukuran sendiri. Pilih ID Card, Belakang atau ID Board. Impor desain kosong berlisensi. Gunakan PDF tanpa skrip, tautan dan formulir untuk menjaga vektor. Pilih thumbnail halaman yang sesuai. Untuk JPG dan PNG pastikan lebar fisik dalam mm dan periksa ppi. Tinggi mengikuti rasio. Desain yang sudah menyatu tidak bisa dipisahkan menjadi teks.

Pilih lapisan, seret bidang atau gagang sudut. Tombol panah menggeser 0,1 mm, Shift menggeser 1 mm. Gunakan X, Y, W dan H untuk ukuran tepat. Geser tampilan melalui bilah gulir setelah memperbesar. Area foto mengikuti crop kru. Periksa kembali kedua sisi jika rasio diubah. Logo memakai PNG atau JPG. Cetakan belakang statis. Teks tetap sama untuk semua kru. Teks isian seperti ID {nik} memakai data kru. {nama_cetak} kembali ke nama lengkap jika kosong. Pilih Terpanjang untuk memeriksa nama panjang.

Klik Pratinjau setelah mengubah posisi. Periksa sisi lain, ukuran 100% dan pembesaran UUID. UUID lengkap adalah pengenal publik. Pastikan tidak bertumpuk dengan tulisan atau QR. Pada template baru UUID ada tepat di pojok kanan bawah, berwarna abu-abu dengan opasitas 40% tanpa kotak latar. Di Board, UUID ada di bawah logo toko aplikasi. Periksa cetak aktual karena jarak ke tepi kurang dari 1 mm. Template tersimpan tetap memakai koordinatnya. Pilih Duplikat preset 2.4 lalu simpan dan terapkan versi baru untuk menggunakan posisi ini. Foto dan desain sumber tidak diubah.

Simpan draf untuk melanjutkan atau Simpan versi untuk menambahkan versi tetap. Buka Riwayat versi untuk memakai kembali atau mengubah salinan. Simpan dengan nama berbeda untuk membuat versi terpisah. Centang Pilih kru tertentu untuk membatasi penerapan. Periksa masalah tiap kru, konfirmasi, lalu tunggu render di Produksi. Gunakan satu versi per ZIP. Untuk kembali, terapkan versi sebelumnya atau Pulihkan preset 2.4. Cadangan membawa aset dan versi.

Ekspor template menghasilkan ZIP manifest dan aset desain. Impor template di proyek tujuan, periksa contoh lokal, lalu simpan dan terapkan. Gunakan hanya aset kosong yang memiliki izin distribusi, tanpa informasi pribadi pada latar, metadata atau tulisan tetap. Jangan memindahkan font berlisensi terbatas. Lakukan cetak uji 100% tanpa skala otomatis. Periksa ukuran, warna, QR, arah dupleks dan keterbacaan UUID.

## Auto Center offline

Buka proyek lalu pilih **Pengaturan → Auto Center**. Fitur ini nonaktif pada proyek baru dan proyek lama. Coba satu foto lewat **Pilih foto proyek → Pratinjau framing**. Sesuaikan posisi, proporsi wajah dan ruang di atas kotak deteksi. Transaksi pratinjau tidak mengubah foto. **Reset** memulihkan isian awal. Tekan **Simpan Auto Center** untuk menyimpan pilihan proyek.

- **Setelah jepret** memproses JPEG penuh yang sudah diterima. **Setelah impor** juga berlaku untuk Foto Manual, foto masuk yang dipilih dan foto baru di Photo Merge. Hasil Photo Merge menunggu persetujuan di Tinjau. Kamera tetap memakai alur Live View biasa.
- Di pratinjau satu foto, pilih **Auto Center** atau **Urungkan Auto Center**. Periksa kecocokan identitas, kedua desain, rambut, bahu dan resolusi. Koreksi manual tetap tersedia. Tekan Simpan hanya setelah cocok.
- Untuk foto lama buka **Tinjau → Auto Center Massal**. Pilih kru atau semua foto. **Batal analisis** berhenti setelah foto berjalan. Usulan yang telah selesai tetap ada saat dibuka kembali. Pilih **Bandingkan** untuk memeriksa Card dan Board. Layar sempit dapat digulir. Pilih hasil per kru, lalu **Setujui pilihan** dan konfirmasikan penggantian crop manual. Pilihan dapat mencakup baris yang disembunyikan filter. Gunakan **Kosongkan** sebelum memilih hasil filter lain.
- **Urungkan pilihan** mengembalikan crop sebelumnya lewat revisi baru. Crop identik dilewati tanpa revisi baru. Saat Auto Center dinonaktifkan, Setujui pilihan terkunci dan Urungkan pilihan tetap tersedia. Jika foto sudah diganti, gunakan riwayat kru dan periksa revisi yang benar. Berkas ekspor terdahulu tetap utuh.
- Tanpa wajah yang jelas, ada beberapa wajah, rambut terpotong, resolusi kurang atau model gagal, periksa secara manual. YuNet mengukur kotak wajah dan titik mata, sehingga batas rambut perlu diperiksa operator. Lihat status di rekap Excel. Waktu foto hanya berasal dari EXIF DateTimeOriginal yang terbaca dan valid.
- Portable memuat runtime CPU, model, sampel publik NASA untuk uji dan folder Lisensi-AI. Tidak perlu instalasi atau unduhan model. Deteksi tidak memilih identitas, menyimpan landmark atau membuat embedding. Foto sumber tetap di proyek lokal.

Pada template kustom, terapkan versi ke kru dahulu. Analisis mengikuti ukuran dan rotasi bidang foto setiap sisi. Usulan menggantikan perataan bidang untuk foto itu. Jika beberapa bidang dalam satu sisi berbeda rasio atau rotasi, gunakan crop manual. Setelah mengganti template periksa kembali crop dan jalankan analisis ulang bila perlu.

## Penyimpanan privat dan pemulihan

- Gunakan folder lokal privat pada NTFS. Pembuatan proyek, cadangan atau pemulihan di Windows membutuhkan drive yang mendukung izin akses. Folder baru dibatasi untuk pemilik, administrator dan sistem. Cadangan migrasi tetap di samping proyek lama. Cadangan otomatis sebelum koreksi identitas atau penerapan template ada di dalam proyek.
- Sebelum perubahan crop massal, aplikasi menyimpan **Titik-Crop-…** di dalam proyek, termasuk bila hanya satu kru dipilih. Isinya snapshot database dan manifest. Foto dan PDF tidak disalin ulang. Data identitas di snapshot tetap sensitif. Untuk memulihkan pilih **Pulihkan cadangan**, pilih Titik-Crop di tempat aslinya lalu folder tujuan baru. Foto asli harus tersedia dan cocok dengan checksum.
- Sebelum bekerja dengan data penting, gunakan **Cadangkan sekarang** untuk membuat salinan lengkap di drive privat lain. Titik crop bergantung pada proyek asal. Cadangan lengkap tetap dapat dipulihkan secara mandiri.
- Versi ini tidak mengubah izin file lama. Periksa **Properti → Keamanan → Tingkat lanjut → Akses efektif** pada proyek dan semua folder Cadangan-… lama di folder induk. Pastikan akun lain tanpa izin proyek tidak dapat membaca database, foto atau hasil. Jika akses terlalu luas, minta pengelola komputer membatasinya dan uji ulang sebelum memakai data nyata.
