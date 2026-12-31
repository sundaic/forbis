# Maskot dan 3D: "Pasar Santri"

Status: **dibangun.** Belum diuji di ponsel asli.

## Arah
Kartun bulat bergaris tinta, wajah sederhana. Bintang delapan emas menjadi penanda seragam. 3D punya fungsi (mengarahkan, menjelaskan status, mengisi layar kosong), bukan hiasan yang menutupi belanja.

## Pemeran
Sumber: `lib/mascot/outfits.ts` (busana, penutup kepala, bawaan).

| `who` | Ciri | Muncul di |
|---|---|---|
| `santri` | Kang Forbi, maskot utama (juga logo `static/brand.svg`): peci, sarung | pasar, status pesanan, layar kosong, galat, masuk/daftar, akun |
| `santriwati` | hijab emas, celemek | header halaman, pusat toko, daftar mitra, tiket |
| `kurir` | helm, paket | pasar, pesanan dikirim |
| `ustadz` | peci putih, janggut, kacamata | pasar, akad, infaq, perjanjian, bantuan |
| `ibu` | keranjang belanja | pasar |
| `koki` | topi koki, sendok | lapak makanan |
| `penjahit` | pita ukur | lapak fashion |
| `desainer` | topi, headset, laptop | lapak jasa |
| `guru` | kacamata, buku | lapak pendidikan, halaman tentang |
| `pengrajin` | caping | lapak lainnya, pengayuh becak |
| `nenek` | kacamata, tongkat | pasar (lebar ≥ 640 px), tentang, cara belanja |
| `anak` | peci, tas sekolah | pasar, kaki halaman |
| `annisa` | balon | pasar, kaki halaman |
| `warga` | peci | pasar (diwarnai ulang lewat `wear`) |

Gerak (`animate.ts`): `idle`, `wave`, `walk`, `cheer`, `think`, `carry`, `point`, `clap`, `dance`, `look`, `work`, `read`.

Di pasar juga ada kucing, burung, awan, lampion, gerobak, becak, matahari atau bulan sesuai jam WIB, dan taburan bintang. Karakter dan lapak bisa diketuk; lapak membuka kategorinya.

## Bentuk
| Komponen | Pakai |
|---|---|
| `Mascot` (gambar diam webp) | di halaman mana pun; tanpa WebGL |
| `MascotStage` (satu karakter bergerak) | paling banyak satu per halaman |
| `PasarSantri` | hanya beranda |

Halaman bayar tanpa maskot; admin hanya gambar diam. Katalog dan halaman lain dengan `PageHeader mascot` menggerakkan karakternya hanya dari lebar 640 px.

## Teknis
- Semua bentuk dibuat di kode (`lib/mascot/characters.ts`), tanpa berkas model dan tanpa pustaka tambahan. Gerak diputar di sendi (`animate`).
- Geometri diam digabung per sendi (`bake`); warna pindah ke simpul sehingga satu material cukup.
- Gambar statis dibuat ulang dengan membuka `/dev/maskot` (hanya development) lalu menyimpan tiap gambar ke `static/mascot/`.
- `stage.ts` berhenti saat tidak terlihat dan membebaskan GPU saat halaman ditinggalkan.
- Balon ucapan berupa HTML. Lapak punya padanan tautan di bagian "Kategori" untuk papan ketik dan pembaca layar.

## Anggaran (diukur di beranda)
| Ukuran | Sekarang | Batas |
|---|---|---|
| Draw call per bingkai | 218 | 250 |
| Segitiga per bingkai | 222 ribu | 250 ribu |

Diukur di WebKit headless selebar 1365 px.

- 3D dimuat setelah konten; teks dan tombol tidak menunggunya.
- Hemat data atau tanpa WebGL: gambar statis. `prefers-reduced-motion`: mulai dalam keadaan jeda.
- Tombol jeda selalu ada (WCAG 2.2.2); pilihan disimpan di perangkat.
- Gerbang `ui-ux.md` tetap berlaku: Lighthouse ponsel ≥ 90. **Belum diukur.**

## Adab
- Busana menutup aurat; tidak ada sentuhan antara karakter laki-laki dan perempuan.
- Tanpa suara dan musik. Tanpa keramaian, stok, atau pembeli yang diklaim nyata (`syariah.md`).
- FMPP ke-43 (2025) membolehkan animasi digital 2D/3D karena tidak berbentuk fisik, dengan syarat tujuannya mubah ([ringkasan](https://app.santrionline.com/bahtsul-masail/menguak-status-pembuatan-film-dan-animasi-fmpp-ke-43-2025)). Contoh yang disebut forum: pendidikan dan dakwah. Penerapan untuk maskot niaga **harus dikonfirmasi ustadz**.
