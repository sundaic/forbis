# Frontend

SvelteKit (adapter-node), Svelte 5 runes, TypeScript strict, Tailwind 4, shadcn-svelte.

## Struktur
```
frontend/src/
  hooks.server.ts      sesi, guard rute, header keamanan
  lib/
    server/api.ts      satu-satunya pemanggil FastAPI
    api/schema.d.ts    dibangkitkan openapi-typescript
    components/ui/     shadcn-svelte
    components/        komponen aplikasi, per fitur
    format.ts          rupiah, tanggal WIB
  routes/
```

## Rute
| Area | Rute |
|---|---|
| Publik | `/`, `/katalog`, `/produk/[slug]`, `/usaha/[slug]`, `/infaq`, `/tentang`, `/privasi`, `/syarat`, `/bantuan` |
| Auth | `/masuk`, `/daftar` (keduanya diakhiri langkah kode OTP) |
| Pembeli | `/pesanan`, `/pesanan/baru`, `/pesanan/[id]`, `/pesanan/[id]/bayar`, `/pesanan/[id]/komplain`, `/pesanan/[id]/refund`, `/pesanan/[id]/bukti`, `/akun`, `/akun/perangkat`, `/tiket`, `/tiket/baru`, `/tiket/[id]` |
| Penjual | `/toko/daftar`, `/toko`, `/toko/produk`, `/toko/produk/[id]`, `/toko/pesanan`, `/toko/pesanan/[id]`, `/toko/saldo`, `/toko/pengaturan`, `/toko/perjanjian` |
| Admin | `/admin`, `/admin/pengguna`, `/admin/usaha`, `/admin/produk`, `/admin/kategori`, `/admin/laporan`, `/admin/komplain`, `/admin/refund`, `/admin/pencairan`, `/admin/infaq`, `/admin/rekonsiliasi`, `/admin/pesanan`, `/admin/bukti-bayar`, `/admin/ekspor`, `/admin/tiket`, `/admin/perjanjian`, `/admin/pengaturan`, `/admin/audit` |

Admin juga punya `/admin/pembayaran`, `/admin/webhook`, `/admin/ledger`, `/admin/koreksi`, dan halaman detail `[id]` untuk pengguna, usaha, produk, pesanan, komplain, refund, pencairan, tiket, laporan, dan perjanjian.

`/toko/daftar` adalah wizard mitra (`registrasi.md`); `/toko/perjanjian` untuk membaca, menandatangani, dan mengunduh. Login admin memakai `/masuk` ditambah langkah TOTP. Kontrak endpoint di `api.md`.

## Data dan form
- Baca lewat `+page.server.ts` `load`; tulis lewat form actions. Tidak ada `fetch` ke FastAPI dari browser.
- Form: sveltekit-superforms + Zod + komponen Form shadcn-svelte. Tetap jalan tanpa JavaScript. Validasi di server FastAPI tetap penentu; error per field dipetakan kembali ke form.
- Filter, pencarian, dan halaman katalog disimpan di URL.
- State global seminimal mungkin: data dari `load`, state lokal dengan `$state`/`$derived`. Jangan simpan data pengguna di variabel modul server (bocor antar permintaan).

## Sesi dan keamanan
- Cookie sesi `HttpOnly`, `Secure`, `SameSite=Lax`.
- Guard rute di `hooks.server.ts`; guard di `+layout.server.ts` saja tidak melindungi form actions.
- CSRF: pengecekan origin bawaan SvelteKit, set `ORIGIN` di produksi.
- CSP lewat `kit.csp`; `img-src` mengizinkan `https://app.buatqris.site` untuk gambar QR.
- Konten dari pengguna tidak dirender dengan `{@html}`.
- adapter-node: naikkan `BODY_SIZE_LIMIT` (bawaan 512 KB, upload foto akan gagal) dan set `ADDRESS_HEADER` supaya IP asli terbaca.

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
- Komponen: Button, Card, Input, Form, Select, Dialog, Alert Dialog (aksi yang tidak bisa dibatalkan), Sheet, Table, Badge (status order), Pagination, Skeleton, Sonner, Empty.
- Setiap daftar punya keadaan loading, kosong, dan gagal. `+error.svelte` untuk 404/500.
- Tombol submit nonaktif saat proses, mencegah kirim ganda.
- Warna brand diatur lewat token tema; tanpa mode gelap di MVP.

## Aksesibilitas, SEO, performa
- WCAG 2.2 AA: label form, fokus terlihat, navigasi keyboard, kontras, target sentuh, status tidak hanya lewat warna.
- Halaman publik: title, description, Open Graph (pratinjau saat dibagikan di WhatsApp), canonical, `sitemap.xml`, `robots.txt`, JSON-LD produk.
- Halaman akun, toko, admin: `noindex`.
- Target di 4G ponsel: LCP < 2,5 detik, INP < 200 ms, CLS < 0,1. Gambar WebP berukuran pas, punya `width`/`height`, lazy di bawah lipatan.

## Test
- Vitest: format rupiah, skema Zod, logika komponen.
- Playwright: daftar → verifikasi usaha → order → bayar (BuatQris palsu) → selesai, di viewport ponsel, tablet, dan desktop; plus cek aksesibilitas axe dan tidak ada scroll horizontal di 320 px.
- CI: `svelte-check`, ESLint, Prettier, build.
