# v2-rebuild
Basis work 77c44b7e6ef3cb9776e60c4c1d4a77c3c68945da. V1 memakai Vue, FastAPI, persetujuan dan rekonsiliasi SQLite. Aset dan aplikasi lama tetap terpisah.
Audit WindowsPhotobooth 7b38cf2 (native/edsdk-bridge, electron/main dan preload, camera.service dan package). Pola yang diambil adalah EVF persisten, proses kamera terpisah, perintah lewat preload dan JPEG dari transfer. Risiko utama adalah callback tanpa identitas setelah putus. Sesi baru harus memutus proses lama. Tidak mengambil kode atau binary referensi.

Kit PASS (python -B tools/check_kit.py). Alur Merge-3 dan pratinjau NIK 000001 PASS, 521/473 ppi. Worker penulis tunggal memiliki transaksi SQLite dan render. Pemantauan EOS memakai kotak masuk dengan konfirmasi manual bagi semua transfer.
