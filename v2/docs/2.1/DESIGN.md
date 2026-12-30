# Tejo Card Studio 2.1.0 · Rancangan meja foto

Desain terkini memakai [tema gelap dan terang serta Kamera Live](TEMA.md). Palet hijau dan tipografi di bagian rancangan awal di bawah merekam tahap sebelum revisi.

## Identitas dan sumber

![Tiga sketsa, uji 16 px dan isi ICO 256 sampai 16 px](logo.png)

Acuan visual [contoh depan bawaan](../../sample/Preview/front.jpg) memperlihatkan simbol hampir persegi, dua siku melengkung hijau tua dan kuning serta logotipe mendatar Trans Jogja Istimewa. Hak adaptasi khusus aplikasi belum terverifikasi. Simbol sementara ini digambar mandiri untuk proyek, tanpa mengekstrak logo atau mengubah artwork cetak. Jangan menganggapnya sebagai persetujuan resmi merek. [Sumber SVG, wordmark, monokrom dan ikon](../../brand/).

1. Lengkung jalur mengapit lensa dengan pantulan negatif. Pada 16 px, pita kuning dan lensa tetap terpisah. Dipilih untuk kontinuitas dengan garis halte.
2. Rute T pada kartu potret. Pada 16 px titik akhir tampak seperti lubang kunci.
3. Kartu kamera dengan bukaan heksagonal. Detail rana menyatu dan bentuk kamera kurang spesifik.

## Dua komposisi yang diperiksa terhadap tugas

A. `halte | EVF kecil | kartu + board | koreksi`. Semua panel tetap di posisi sama tetapi sebelum memotret sebagian besar bidang menganggur. Pada v2.0 EVF hanya setinggi 32vh atau kurang, gambar terus berubah saat pemeriksaan.

B. `halte | NIK + EVF dominan | kendali` lalu `halte | JPEG | kartu + board | koreksi`. Pilih B. Gambar utama beralih ketika JPEG lengkap, kedua bukti terlihat sekaligus tanpa klik untuk pindah layar. Identitas di atas dan jepret/simpan di kanan bawah, rentang gerak pendek. Di ruang sempit kendali sekunder pindah ke panel yang bisa ditutup. Format tabel untuk data, bilah rute untuk lima tahap, bukan statistik terpisah. Semua teks rata kiri kecuali angka dan penanda urutan.

Warna jalur #064b40, tinta #17352f, kertas hangat #f6f6f2, abu foto #e4e4e4, kuning jepret #ffca42, fokus #075fcc. Segoe UI Variable dan Segoe UI lokal, angka tabular, teks 14–16 px. Ritme 4/8/12/16/24, kontrol 34–38 px, radius 6 px. Motif halte menyampaikan progres sebenarnya.

## Panduan yang dibaca dari GitHub

| Sumber dipatok | Lisensi dan pemakaian |
|---|---|
| [Anthropic frontend-design](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/frontend-design) | Apache 2.0 menurut LICENSE.txt skill. Mengganti panel sambutan dengan formulir kerja, satu motif visual berbasis rute. |
| [Vercel web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/web-design-guidelines) | MIT menurut README repo. Snapshot references/command.md SHA256 d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234. Label, fokus, formulir, daftar panjang, pesan asinkron. Routing web tidak relevan untuk file lokal. |
| [Microsoft playwright-cli](https://github.com/microsoft/playwright-cli/tree/030f1f2d2e9462631507ec8a4957d79d5f9ae5c5/skills/playwright-cli) | Apache 2.0. Locator sesuai peran, siklus keyboard dan screenshot menggunakan API Playwright dengan adaptor dialog lokal, dipisahkan dari smoke Electron. |

Panduan diterapkan pada Angular standalone, CSS lokal dan Electron. Tidak ada skrip skill atau konten privat dikirim ke pihak lain. Playwright hanya dependensi pengembangan.
