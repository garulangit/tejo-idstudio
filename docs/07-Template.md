# Kalibrasi KruID 2027

Tiga PDF kosong ada di renderer/Templates. Gunakan renderer/mapping.json sebagai sumber koordinat dan hash. coordinates.csv hanya untuk dibaca. Contoh renderer di renderer/render.py mendukung satu orang, foto dengan crop tengah, dua desain PDF serta JPG dan pembacaan font lokal. Ekspor PNG, editor, crop wajah, penggabungan dan batch adalah bagian aplikasi yang perlu diimplementasikan.

| Sisi | Halaman mm | Area foto terlihat, x y lebar tinggi dalam pt | Perilaku |
| --- | --- | --- | --- |
| Kartu depan | 84,355 × 129,872 | 67,9982 125,0710 97,6842 132,5418 | Garis sudah ada. Gunakan bukaan master. |
| Kartu belakang | 84,355 × 129,872 | Tidak ada | Salin PDF tetap utuh. QR tetap. |
| ID Board | 190,906 × 129,881 | 41,4376 113,3976 107,7798 146,1383 | Gambar bingkai putih dengan garis hijau 2,8346 pt sebelum foto. |

Semua halaman menggunakan origin media (-1,-1). Koordinat mapping diukur dari kiri atas halaman tampak, X ke kanan, Y ke bawah, satuan pt. Rect adalah x,y,w,h. PyMuPDF memerlukan x,y,x+w,y+h. PDF mentah memerlukan media_xmin+x, media_ymax-y-h. UI memperhitungkan offset ruang kosong, zoom dan rasio piksel. Jangan menambah offset lagi pada PyMuPDF. Hasil raster PyMuPDF 300 dpi dibulatkan keluar, kartu 997 × 1534, board 2255 × 1535. Jangan mengubah ukuran ke standar kartu bank.

| Elemen | Font dan ukuran awal | Center X | Baseline Y |
| --- | --- | --- | --- |
| Nama kartu | Poppins Bold 14,46527 | 116,69230 | 285,91955 |
| Jabatan kartu | Poppins Bold 7,52813 | 116,66532 | 302,08513 |
| Nomor kartu | Poppins Regular 10,31944 | 116,48457 | 316,10035 |
| Nama board | Impact 36 | 341,42838 | 157,08270 |
| Jabatan board | Impact 48 | 340,64677 | 251,15350 |

Teks kartu berbentuk kurva. Poppins dipilih lewat kecocokan bentuk. Impact terbaca dari instruksi PDF board, skala horizontal 0,9946. Gunakan font lengkap dari sistem atau pilihan operator yang berhak menggunakannya. Subset tertanam hanya mencakup beberapa huruf. Oswald Bold hanya untuk simulasi bertanda. Jangan loloskan preview ke ekspor vendor. Sediakan diagnostik dan penanganan lokal jika Impact tidak tersedia. Font lain pada desain adalah elemen tetap.

Terapkan prefix ID sekali saja. safe_box dan min_pt adalah usulan batas muat. sample_ink_box hanya bukti untuk teks referensi. Hitung advance tanpa kerning lalu validasi semua batas tinta, termasuk aksen. Jika melebihi batas sesudah shrink, tahan untuk koreksi bidang Nama Cetak atau Jabatan tanpa memotong. Koreksi template dilakukan pada versi baru, ada undo/reset, simpan ukuran halaman, hash, penempatan per field, preview dan tes cetak. Perubahan tidak menggeser pekerjaan yang sudah disetujui. Berkas Filled bukan sumber produksi.

QR pada kartu belakang terbaca secara digital dari PDF pada 150 dan 300 dpi. Periksa hasil pindai cetakan fisik dan kesesuaian tujuan akhir. Sebagian logo dan QR sekitar 200 ppi efektif. Master tidak memiliki BleedBox tersendiri. Konfirmasi kepada vendor sebelum final. Jangan menambah bleed, membentangkan format, meraster seluruh PDF atau menjanjikan PDF/X tanpa spesifikasi dan uji.
