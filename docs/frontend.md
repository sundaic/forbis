# Frontend

SvelteKit (adapter-node), Svelte 5 runes, TypeScript strict, Tailwind 4, shadcn-svelte.

## Struktur
```
frontend/src/
  hooks.server.ts      sesi, guard rute, header keamanan
  lib/
    server/api.ts      satu-satunya pemanggil FastAPI
    api/               klien dan tipe, dibangkitkan @hey-api/openapi-ts (`make types`)
    components/ui/     shadcn-svelte
    components/        komponen aplikasi, per fitur
    format.ts          rupiah, tanggal WIB
  routes/
```

## Rute
| Area | Rute |
|---|---|
| Publik | `/`, `/katalog`, `/produk/[slug]`, `/usaha/[slug]`, `/keranjang`, `/infaq`, `/tentang`, `/cara-belanja`, `/privasi`, `/syarat`, `/bantuan`, `/sitemap.xml` |
| Auth | `/masuk`, `/daftar` (keduanya diakhiri langkah kode OTP) |
| Pembeli | `/checkout`, `/pesanan`, `/pesanan/[id]`, `/pesanan/[id]/bayar`, `/pesanan/[id]/komplain`, `/pesanan/[id]/refund`, `/pesanan/[id]/bukti`, `/akun`, `/akun/perangkat`, `/tiket`, `/tiket/baru`, `/tiket/[id]` |
| Penjual | `/toko/daftar`, `/toko`, `/toko/produk`, `/toko/produk/[id]`, `/toko/pesanan`, `/toko/pesanan/[id]`, `/toko/saldo`, `/toko/pengaturan`, `/toko/perjanjian` |
| Admin | `/admin`, `/admin/pengguna`, `/admin/usaha`, `/admin/produk`, `/admin/kategori`, `/admin/laporan`, `/admin/komplain`, `/admin/refund`, `/admin/pencairan`, `/admin/infaq`, `/admin/rekonsiliasi`, `/admin/pesanan`, `/admin/bukti-bayar`, `/admin/ekspor`, `/admin/tiket`, `/admin/perjanjian`, `/admin/pengaturan`, `/admin/audit` |

Admin juga punya `/admin/pembayaran`, `/admin/webhook`, `/admin/ledger`, `/admin/koreksi`, dan halaman detail `[id]` untuk pengguna, usaha, produk, pesanan, komplain, refund, pencairan, tiket, laporan, dan perjanjian.

`/toko/daftar` adalah wizard mitra (`registrasi.md`); `/toko/perjanjian` untuk membaca, menandatangani, dan mengunduh. Login admin memakai `/masuk` ditambah langkah TOTP. Kontrak endpoint di `api.md`.

## Data dan form
- Baca lewat `+page.server.ts` `load`; tulis lewat form actions. Tidak ada `fetch` ke FastAPI dari browser.
- Form: form action bawaan SvelteKit dengan `{@attach enhance(busy)}`, tanpa superforms/Zod. Tetap jalan tanpa JavaScript. FastAPI satu-satunya validator; pesan per kolom ditampilkan lewat `Field`.
- Filter, pencarian, dan halaman katalog disimpan di URL.
- Keranjang disimpan di cookie (`slug`, `qty`); harga selalu diambil ulang dari API. Satu checkout per toko.
- State global seminimal mungkin: data dari `load`, state lokal dengan `$state`/`$derived`. Jangan simpan data pengguna di variabel modul server (bocor antar permintaan).

## Sesi dan keamanan
- Cookie sesi `HttpOnly`, `Secure`, `SameSite=Lax`.
- Guard rute di `hooks.server.ts`; guard di `+layout.server.ts` saja tidak melindungi form actions.
- Berkas privat lewat `/berkas/[id]` (API yang memutuskan hak akses).
- CSRF: pengecekan origin bawaan SvelteKit, set `ORIGIN` di produksi.
- CSP lewat opsi `csp` di `vite.config.ts` (SvelteKit 3); `img-src` mengizinkan `https://app.buatqris.site` untuk gambar QR.
- Konten dari pengguna tidak dirender dengan `{@html}`.
- adapter-node: naikkan `BODY_SIZE_LIMIT` (bawaan 512 KB, upload foto akan gagal) dan set `ADDRESS_HEADER` supaya IP asli terbaca.

## Umpan balik
- Hasil aksi: `FormMessage` (tanpa JavaScript tampil di tempat, dengan JavaScript jadi toast lewat `lib/toast.svelte.ts`). Sukses hilang sendiri; galat menetap sampai ditutup, dikirim ulang, atau pindah halaman.
- Kirim form: `{@attach enhance(busy)}` memberi spinner, mengunci tombol, mempertahankan isian bila koneksi gagal, dan memfokuskan kolom yang salah.
- Pindah halaman: bilah loading di atas. Offline: pemberitahuan.
- Aksi permanen wajib konfirmasi; daftar punya keadaan kosong dan gagal yang berbeda.

## Halaman bayar
- Tampilkan QR (`qr_url`), `total_amount` besar dengan tombol salin, rincian biaya, hitung mundur.
- Teks: "Bayar persis sesuai nominal".
- Selama `pending`, `invalidate` tiap 5 detik dan berhenti saat tab tersembunyi. Backend yang membatasi cek ke BuatQris (20 detik).
- Kedaluwarsa: tombol "Buat QR baru". Lunas: pindah ke detail pesanan.
- Tombol "Saya sudah bayar" memicu cek status; bila tetap `pending`, form unggah bukti.
- Pembayaran dimatikan admin: tampilkan pemberitahuan, bukan QR.
- Mode testing: label "SANDBOX" terlihat jelas.

## Desain
Warna, tipografi, layar kunci, dan gerbang kualitas ada di `ui-ux.md`.
- Mobile first mulai lebar 320 px; aturan responsif per perangkat ada di `ui-ux.md`.
- Saat implementasi CSS, cek dulu panduan web modern (skill `modern-web-guidance`).
- Komponen bersama di `lib/components`; dari shadcn-svelte hanya yang dipakai (Button, Badge). Konfirmasi aksi permanen memakai `<details>` supaya jalan tanpa JavaScript.
- Setiap daftar punya keadaan kosong dan gagal. `+error.svelte` untuk 404/500.
- Tombol submit nonaktif saat proses, mencegah kirim ganda.
- Warna brand diatur lewat token tema; tanpa mode gelap di MVP.

## Beranda
Panel hijau berisi salam, judul, dua tombol ("Mulai belanja", "Buka toko"), dan pasar 3D (`components/PasarSantri.svelte`); di bawahnya tiga janji, "Kategori", "Produk terbaru", dan "Toko alumni". Mengetuk lapak membuka `/katalog?category=<slug>`; mengetuk karakter memunculkan balon ucapan. Tautan "Kategori" adalah padanan lapak untuk papan ketik dan pembaca layar.

## Maskot dan 3D
Maskot (`lib/mascot/`) dibangun dari bentuk dasar di kode, tanpa berkas model. Pemeran ada di `karakter-3d.md`.

| Komponen | Isi |
|---|---|
| `PasarSantri` | pasar 3D (`market.ts`), hanya beranda; cadangannya tiga gambar diam |
| `MascotStage` | satu karakter bergerak (`pose`, opsional `who`/`action`; `wide` = gambar diam di bawah 640 px) |
| `Mascot` | gambar diam `static/mascot/<pose>.webp`, tanpa WebGL |
| `MotionToggle` | tombol jeda, muncul di setiap adegan yang bergerak |

- Daftar pose di `poses.ts` (nama = `<who>-<action>`); gambar dibuat ulang lewat `/dev/maskot` (hanya development).
- `PageHeader` dengan prop `mascot` menjadi banner berkarakter bergerak (`wide`); `Empty` dengan prop `mascot` memakai gambar diam.
- Selain header, karakter bergerak ada di status pesanan (`StatusPanel`) dan wizard `/toko/daftar`. Halaman bayar tanpa maskot; admin hanya gambar diam.
- 3D dimuat belakangan. Hemat data atau tanpa WebGL: gambar diam. `prefers-reduced-motion`: mulai dalam keadaan jeda. Adegan berhenti saat tidak terlihat.

## Kelas tampilan bersama (`routes/layout.css`)
| Kelas | Pakai |
|---|---|
| `lift` | kartu yang bisa diketuk: terangkat, miring mengikuti mouse (`lib/tilt.ts`, dipasang sekali di `+layout.svelte`), berkilau |
| (otomatis) | `<a>`/`<button>` `rounded-full` dengan `bg-primary` atau `bg-gold` jadi tombol 3D yang turun saat ditekan |
| `flat` | mengecualikan elemen dari tombol 3D, mis. tab aktif |
| `panel-brand` + `pattern-stars` | panel hijau bermotif bintang |
| `rise`, `pop-in`, `reveal` | animasi masuk; `title-accent` garis emas di bawah judul |

## Aksesibilitas, SEO, performa
- WCAG 2.2 AA: label form, fokus terlihat, navigasi keyboard, kontras, target sentuh, status tidak hanya lewat warna.
- Halaman publik: title, description, Open Graph (pratinjau saat dibagikan di WhatsApp), canonical, `sitemap.xml`, `robots.txt`, JSON-LD produk.
- Halaman akun, toko, admin: `noindex`.
- Target di 4G ponsel: LCP < 2,5 detik, INP < 200 ms, CLS < 0,1. Gambar WebP berukuran pas, punya `width`/`height`, lazy di bawah lipatan.

## Test
- Vitest: format rupiah, kontras tema, keranjang, klien API, helper tiap area, maskot (`animate`, `bake`, pose dan berkas gambarnya), kemiringan kartu.
- Playwright: daftar → verifikasi usaha → order → bayar (BuatQris palsu) → selesai, di viewport ponsel, tablet, dan desktop; plus cek aksesibilitas axe dan tidak ada scroll horizontal di 320 px.
- CI: `svelte-check`, ESLint, Prettier, build.

## Aturan kerja
- Browser tidak memanggil FastAPI. `load` dan form actions memakai `apiClient(event)`; ia membawa sesi dan IP pengunjung.
- Tipe tidak ditulis tangan: ubah backend, `make types`, commit hasilnya. CI menolak bila berbeda.
- Guard rute di `hooks.server.ts`; kegagalan selain 401 saat memeriksa akun ditampilkan sebagai galat, bukan dianggap keluar.
- Foto contoh dan lisensinya ada di `backend/demo/CREDITS.md`.

## Status
Halaman publik, akun, belanja, pusat toko, dan panel admin sudah dibangun (roadmap F0 sampai F5 di sisi web). Belum: deploy web (`Dockerfile.web`, layanan di compose dan Caddy, `ORIGIN`, `BODY_SIZE_LIMIT=6M`, `ADDRESS_HEADER`), Playwright + axe, `sitemap` di `robots.txt` setelah domain ada, dan uji pengguna.
