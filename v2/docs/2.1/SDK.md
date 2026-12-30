# Audit integrasi Canon EDSDK 13.20.10

## Sumber dan izin

Pemilik paket mengonfirmasi ZIP Windows diunduh langsung dari portal Canon tanpa modifikasi. Pemeriksaan lokal tidak menemukan tanda tangan Authenticode pada kedua DLL x64. Tidak tersedia hash pembanding dari penerbit. Hash di bawah mengidentifikasi berkas yang diperiksa, bukan pengesahan kriptografis oleh Canon.

| Berkas | SHA-256 |
|---|---|
| EDSDK_v13.20.10_Windows.zip | `350eeb03793a9d74c51a07f51e02275ebae8cc29186eb69fe27783c2921a344c` |
| EDSDK_64/Dll/EDSDK.dll | `f3ad2d1801f0956a47b790b6e1b2a41922ad39d4258d24ea52a34a32fb42b3e7` |
| EDSDK_64/Dll/EdsImage.dll | `d823509b7be432f721285508ccfdb483e90835164d5a1ae78baf2357d8b037f5` |

readme.txt merinci ketentuan Independent JPEG Group. Ketentuan itu tidak membuktikan izin redistribusi Canon. Paket standar dan Git tidak membawa SDK, header, PDF, contoh atau pustaka Canon. Build privat memerlukan hak penggunaan yang sesuai dan menyertakan pengakuan IJG.

## Inventaris

247 entri diperiksa dan diekstrak ke area privat di luar repositori, 15.612.210 byte sebelum kompresi. Jalur, duplikat, tautan dan ukuran diperiksa sebelum menulis. CRC setiap berkas dibaca. Sampel serta DLL tidak dijalankan dalam lingkungan Linux.

- ReleaseNote.txt menyatakan 13.20.10, 24 September 2025. EDSDK.dll 13.20.10.6402 dan EdsImage.dll 3.19.0.6400 adalah pasangan dari paket yang sama.
- EDSDK/Dll dan EDSDK/Library untuk x86. EDSDK_64/Dll berisi PE32+ AMD64. EDSDK_64/Library/EDSDK.lib tersedia untuk import statis. Bridge menyelesaikan simbol secara dinamis sehingga jalur USB tetap bekerja tanpa runtime Canon.
- EDSDK/Header memuat EDSDK.h, EDSDKTypes.h dan EDSDKErrors.h. EDSDK_API_EN.pdf menjadi acuan API, model, thread dan perintah. Contoh CameraControl tersedia dalam C#, VB dan Visual C++. Ada juga MultiCamCui dan diagram PDF.
- [Laporan kompatibilitas](KAMERA.md) membedakan daftar Canon dari cakupan bridge. Lihat [petunjuk instalasi](../../README.md).

## Hasil audit ABI dan siklus hidup

| Area | Pemeriksaan dan keputusan |
|---|---|
| Resolusi simbol | 26 nama fungsi di canon_api.hpp ditemukan di header dan tabel ekspor EDSDK.dll x64 melalui pembacaan statis. EDSAPI dan EDSCALLBACK memakai konvensi Windows. Bridge menggunakan WINAPI, pointer 64 bit, indeks dan ukuran properti 32 bit, panjang stream serta transfer 64 bit. |
| Layout | Pack 8. Ukuran Device 520, Capacity 12, Item 288, Choices 524 byte. Offset nama 20, format 276 dan waktu 280. Static assertions struktur pada header pemasok lulus memakai typedef Linux 64 bit. Assertions bridge lulus dalam kompilasi MSVC x64 terpisah. |
| Thread | Inisialisasi COM STA, loop pesan, EdsGetEvent, panggilan kamera, penutupan sesi dan terminasi SDK terurut di thread bridge. Reader Python berakhir sebelum pipa ditutup, dengan batas waktu saat proses tidak merespons. |
| Event dan memori | Handler objek menahan referensi transfer sampai event selesai. Pembatalan RAW, transfer tak diharapkan, ukuran salah dan kegagalan unduh dipisahkan dari jalur selesai. Guard RAII melepas referensi. ID sesi dan jepretan diperiksa sebelum file diterima. |
| Pengaturan | Simpan SaveTo, EVF Mode, output dan ISO. Gunakan descriptor ISO yang dilaporkan. Lepaskan tombol shutter dan perintah fokus. Saat sesi ditutup normal, pulihkan setelan yang diubah. Sambungan terputus mendadak dapat mencegah pemulihan. |
| Kamera sibuk | Ulang terbatas untuk operasi idempoten. EVF menunggu frame berikutnya saat sibuk. Perintah jepret dan transfer tidak diulang. Kode galat tak dikenal disertai nilai heksadesimal. |
| Impor | Dialog OS dimiliki proses utama. Hanya dua nama tetap di EDSDK_64/Dll dan satu akar paket dipakai. Tolak ZIP rusak, ganda, terenkripsi, symlink, traversal, ukuran di luar batas, format salah dan checksum tidak cocok. Verifikasi di direktori sementara sebelum memindahkan folder lama dan memasang pasangan baru. |
| Pemuatan | CMake menyematkan kedua hash ke bridge produksi dari canon-lock.json. Bridge memverifikasi ulang SHA-256 sebelum LoadLibraryExW dan mempertahankan handle baca. Jalur pencarian dibatasi ke runtime dan sistem. Target test_bridge dan test_runtime khusus pengujian tidak disalin ke paket. |

## Reproduksi

Jalankan `python -m unittest test_sdk test_camera_real` untuk kasus sintetis. Di Windows, `pwsh -File ./build.ps1` mengompilasi bridge, menjalankan uji PTP, memeriksa penolakan runtime palsu oleh bridge produksi lalu menguji transport dengan target sintetis terpisah. Untuk build privat berizin, atur CANON_SDK_ZIP lalu jalankan `pwsh -File ./build.ps1 -Canon`. Opsi itu diblokir di Actions. Jangan membagikan ZIP privat atau mengunggah SDK.
