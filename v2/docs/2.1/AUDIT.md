# Audit meja operator Tejo Card Studio

Basis main 18775a7cbb51e180617e401069b14ebd06076ec0, folder v2 identik dengan tag 2.0.0 (992a6c1). Reproduksi dengan tools/ui/run.cjs --before pada commit audit bbb4cb8 sebelum perubahan UI, Chromium, Angular produksi dan proses Python sebenarnya. Dialog dan perantara Electron diganti adaptor lokal. Lihat [gambar sebelum](layar/) berawalan awal. Semua identitas dan gambar sintetis. Hasil ini tidak mengukur pemahaman atau kecepatan manusia.

| Prioritas dan lokasi v2.0 | Reproduksi dan bukti | Dampak | Perbaikan dan penerimaan |
|---|---|---|---|
| P0 · studio.html:55 & studio.ts:128 | Jepret lalu periksa [tinjauan](layar/awal-1366-tinjau.png). Angka chart Live View berganti saat proof JPEG tetap | Risiko operator menyamakan frame bergerak dengan hasil final | Bekukan tampilan pada sumber JPEG terpilih, tampilkan NIK dan kedua proof. Uji dua jepretan, panah, token lama dan satu penyimpanan |
| P0 · studio.py:453 | select menulis presensi, bahkan saat meninjau hasil batch | Riwayat kehadiran palsu bila dipakai sebagai antrean tinjau | Jalur tinjau mandiri tanpa presensi. Bandingkan jumlah sebelum dan setelah koreksi |
| P0 · main.cjs:230 | last.json bergantung pada userData yang mengikuti nama produk | Risiko proyek terakhir tampak hilang setelah ganti nama | Uji baca konfigurasi lama dari salinan, lindungi file lama dan buka ulang |
| P1 · studio.html:24 | Muat master 600. Layar berubah menjadi [Photo Merge](layar/awal-1366-merge.png) meskipun master tidak berisi foto | Salah konteks pemrosesan | Dua pintu terpisah dengan validasi, status dan koreksi sesuai jenis. Pastikan tidak ada batch tertukar |
| P1 · studio.html:22 | Buka proyek latihan, cari Uji Live View, lalu pilih kru | Uji fisik tidak terlihat dari Foto latihan, operator harus ke Pengaturan | Bedakan diagnostik fisik dari simulator. Tampilkan kondisi bridge dan cara pulih sebelum memilih kru |
| P1 · style.css:100 | Lihat [kamera](layar/awal-1366-kamera.png). Foto hanya di kolom 29%, area desain kosong | Sulit memeriksa fokus | Foto dominan sebelum jepret, rasio tetap, dua hasil dan aksi simpan dalam layar |
| P1 · studio.html:42 | Muat 600 dan buka [Kru](layar/awal-1366-kru.png) lalu [Produksi](layar/awal-1366-produksi.png). Tinggi dokumen 6201 dan 18279 px | Hanya 100 kru pertama tanpa pencarian, aksi hilang saat menggulir produksi | Tabel bergulir dengan filter, halaman dan toolbar tetap. Jangkau NIK terakhir dan subset valid |
| P1 · main.cjs:246 | Minimum tinggi 620 melebihi 614 piksel efektif sebelum taskbar | Risiko aksi terpotong di laptop | Kurangi minimum, ukur posisi aksi di empat viewport dan jendela pendek |
| P2 · studio.html:30 & studio.ts:375 | Tab ke panah halaman atau pilih dengan mouse, inspeksi nama dan fokus | Tombol simbol tanpa deskripsi, blur global | Nama aksi aksesibel, fokus kontekstual dan siklus keyboard |
| P2 · studio.html:9 | [Proyek](layar/awal-1093-proyek.png) menonjolkan sambutan, Pengaturan mencampur format dan cadangan | Beban pencarian tindakan (hipotesis) | Akses proyek, cadangan, format dan perangkat langsung dari navigasi dengan alasan jika belum tersedia |

## Pemeriksaan lanjutan

| Prioritas dan lokasi | Reproduksi dan bukti | Dampak | Perbaikan dan penerimaan |
|---|---|---|---|
| P0 · Data Kru pada 5164f43 | Cari satu NIK dan tekan Enter. Jejak perintah memuat info, create, edit, select | Pencarian data dapat mencatat hadir | Batasi pemilihan ke Foto dan Tinjau. Uji di fbf25f9 mempertahankan nol hadir dan tombol Sunting tanpa select |
| P1 · Tinjauan | Putar Board saja saat meninjau ulang kartu. Kartu identik dapat tidak mengirim load kedua | Operator tidak dapat menyimpan koreksi | Muat kedua bukti dengan token yang sama. Di ruang 1093 × 614 simpan aktif setelah rotasi dan kedua bukti tampil |
| P1 · Proyek | Kembali ke Proyek saat sudah ada proyek aktif | Tidak ada pintu untuk membuat proyek lain tanpa memulai ulang | Tombol Proyek baru dan Batal. Uji membuat proyek kedua, NIK awal nol dan dua nama sama |

Ukuran pengujian, waktu dan hasil ulang ada di [QA](QA.md). Tidak tersedia Impact berlisensi di Linux. Batas simulasi berlaku hingga produksi dan penolakan ekspor. Struktur paket percetakan diuji terpisah dengan fixture PDF.
