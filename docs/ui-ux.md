# UI/UX

## Arah
**Simpel, cantik, rapi, menarik; fungsi lengkap tanpa terasa ramai.** Nuansa tenang, amanah, hangat. Pengguna beragam usia, mayoritas di ponsel. Ciri khas: motif bintang delapan yang halus dan **kartu akad** di halaman bayar. Islami lewat adab dan kejelasan, bukan dekorasi berlebihan.

## Cara menjaga tetap simpel
1. Satu layar, satu tujuan, satu tombol utama.
2. Tampilkan yang sering dipakai; sisanya di balik "Lainnya" atau bagian lipat.
3. Form hanya meminta yang dibutuhkan saat itu; selebihnya terisi otomatis atau opsional.
4. Verifikasi mitra tetap ketat, tetapi disajikan bertahap: satu topik per langkah, bisa dilanjut kapan saja.
5. Fitur baru harus menempati pola yang sudah ada, bukan menambah jenis layar baru.

## Warna
| Token | Nilai | Pakai | Kontras |
|---|---|---|---|
| primary | `#0F6B4F` hijau | tombol utama, tautan | putih di atasnya 6,49 |
| background | `#FBF9F4` krem | latar | |
| foreground | `#1C2420` | teks | 15,09 |
| muted-foreground | `#56615B` | teks sekunder | 6,13 |
| gold | `#C9A227` emas | hiasan, label, teks gelap di atasnya | 6,56 |
| warning-text | `#7A5C00` | peringatan | 5,94 |
| destructive | `#B42318` | hapus, gagal | 6,25 |

Semua pasangan teks di atas lolos WCAG AA. Emas tidak dipakai sebagai warna teks di latar krem.

## Tipografi dan ruang
- Plus Jakarta Sans untuk semua; Amiri hanya untuk teks Arab. Font disimpan sendiri (CSP).
- Teks dasar 16 px, 14 px di ponsel (input selalu 16 px supaya iOS tidak zoom); skala 14/16/18/20/24/32, judul memakai `clamp()`. Angka uang `tabular-nums`.
- Kelipatan 4 px; radius 12 px; target sentuh minimal 44 px di tablet ke atas.
- **Ponsel dibuat ringkas** (< 640 px): ukuran dasar 14 px (input tetap 16 px), target sentuh sekitar 35 sampai 40 px (WCAG 2.2 AA mensyaratkan 24 px), header satu baris, keterangan pelengkap disembunyikan, angka dan pintasan berjajar.

## Responsif
Dirancang dari ponsel, lalu diperluas. Tanpa scroll horizontal mulai lebar **320 px**.

| Lebar | Navigasi | Grid produk | Filter | Detail |
|---|---|---|---|---|
| < 640 px (ponsel) | bar bawah: Beranda, Cari, Pesanan, Akun | 2 kolom | bottom sheet | satu kolom, tombol aksi menempel di bawah |
| 640–1023 px (tablet) | bar atas | 3 kolom | sheet samping | satu kolom lebih lebar |
| ≥ 1024 px (laptop) | bar atas | 4 kolom | panel kiri tetap | dua kolom: foto dan aksi |
| ≥ 1440 px | sama, konten maks 1280 px | 5 kolom | sama | sama |

- Toko dan admin: bar bawah di ponsel, sidebar di ≥ 1024 px.
- Tabel menjadi daftar kartu di ponsel.
- Dialog menjadi drawer di ponsel.
- Komponen yang dipakai di kolom berbeda memakai container query, bukan breakpoint layar.
- Perhatikan safe area (notch), keyboard virtual (tombol tidak tertutup; pakai `dvh`), mode lanskap, dan zoom teks 200%.
- Hover hanya pelengkap; semua aksi bisa dengan sentuh dan keyboard.
- Gambar `srcset`/`sizes` sesuai lebar, rasio tetap supaya tata letak tidak melompat.

## Fungsi tinggi, klik sedikit
| Tempat | Pintasan |
|---|---|
| Katalog | cari selalu terlihat, chip kategori, filter tersimpan di URL |
| Produk | tombol Pesan menempel, bagikan ke WhatsApp |
| Bayar | salin nominal, simpan QR, cek status |
| Pesanan | garis waktu dan satu tombol "langkah berikutnya" |
| Toko | daftar "perlu tindakan" di atas, ubah tersedia/habis langsung, duplikat produk |
| Admin | antrean tindakan dengan jumlah, pencarian global pesanan |

## Layar kunci
```
Beranda (ponsel)          Bayar                     Daftar mitra
+----------------------+  +----------------------+  +----------------------+
| Forbis        [Akun] |  | Total bayar          |  | Langkah 2 dari 5     |
| [Cari produk/jasa  ] |  | Rp 112.237  [Salin]  |  | ####------           |
| Kategori  o o o o >  |  |      [ QRIS ]        |  | Data alumni          |
| +--------+ +-------+ |  | Berlaku 14:59        |  | Pesantren  [_______] |
| | foto   | | foto  | |  | --- Akad ---         |  | Angkatan   [_______] |
| | Nama   | | Nama  | |  | Jual beli: barang X  |  | Referensi  [_______] |
| | Rp     | | Rp    | |  | Penjual, ongkir,     |  |                      |
| +--------+ +-------+ |  | infaq dari penjual   |  | [Simpan & lanjut]    |
| Beranda Cari Pesanan |  | [Saya sudah bayar]   |  | Kembali              |
+----------------------+  +----------------------+  +----------------------+
```

## Aturan pengalaman
- Lihat katalog tanpa akun; akun diminta saat order, lalu kembali ke produk yang sama.
- Dari produk ke order terkirim maksimal 3 layar.
- Daftar pembeli satu layar; input kode mendukung tempel dan `autocomplete="one-time-code"`.
- Wizard mitra: progres terlihat, simpan otomatis per langkah, contoh foto KTP yang benar, status review jelas.
- Kesalahan dijelaskan di dekat kolomnya beserta cara memperbaiki.
- Status order berupa ikon dan teks, bukan warna saja.
- Kosong, memuat, gagal, dan offline dirancang untuk tiap layar.
- Waktu ditulis lengkap dengan "WIB".

## Bahasa
Sederhana dan santun. Salam "Assalamu'alaikum" di beranda pengguna dan email. Contoh: "Alhamdulillah, pembayaran diterima." Hindari istilah teknis dan nada memaksa.

## Sistem desain
| Pola | Aturan |
|---|---|
| Panel brand | gradasi hijau tua dengan motif bintang (`panel-brand pattern-stars`): hero, banner halaman, kaki halaman |
| `PageHeader` | judul polos bergaris emas; dengan `mascot` menjadi banner berkarakter (bergerak dari lebar tablet) |
| `Empty` | keadaan kosong; dengan `mascot` menampilkan karakter diam sebagai ganti ikon |
| Kartu 3D | `lift`: terangkat saat hover, miring mengikuti mouse, mengecil saat ditekan |
| Tombol 3D | tombol pil hijau atau emas punya sisi bawah dan turun saat ditekan |
| Jeda | setiap adegan yang bergerak terus punya tombol jeda (WCAG 2.2.2); pilihan disimpan di perangkat |

Miring dan kilau hanya untuk mouse; sentuhan tetap mendapat efek tekan. Kelasnya dirinci di `frontend.md`, maskot di `karakter-3d.md`.

## Gerak
Transisi antarmuka sekitar 120 sampai 250 ms; animasi masuk dan lompatan maskot paling lama 0,6 detik. `prefers-reduced-motion` mematikan efek dan memulai adegan 3D dalam keadaan jeda.

## Gerbang kualitas
- [ ] Prototipe layar kunci di ponsel, tablet, dan laptop disetujui sebelum dikodekan penuh.
- [ ] Uji dengan 5 orang (minimal 2 calon penjual yang kurang akrab teknologi).
- [ ] Diperiksa di 320, 390, 768, 1024, 1440 px, potret dan lanskap.
- [ ] Dicoba di ponsel Android dan iPhone sungguhan.
- [ ] axe tanpa temuan serius; navigasi keyboard lengkap.
- [ ] Lighthouse ponsel ≥ 90 untuk performa, aksesibilitas, SEO di halaman publik.
