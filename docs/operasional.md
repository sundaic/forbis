# Operasional

## Lingkungan
| Lingkungan | BuatQris | Catatan |
|---|---|---|
| lokal | palsu atau `test=1` | `EMAIL_BACKEND=console` |
| staging | `test=1`, `FEE_BY=user` | DB dan kunci sendiri, dilindungi basic auth atau daftar IP, `noindex` |
| produksi | asli | |

Produksi gagal start bila: `EMAIL_BACKEND` bukan `smtp`, `PUBLIC_BASE_URL` bukan https, SMTP atau `ADMIN_ALERT_EMAIL` kosong, `BUATQRIS_FEE_BY` bukan `user`, `BUATQRIS_TEST=true`, atau dokumen legal masih berisi isian `[...]`.

## Compose (Fase 6)
| Layanan | Isi |
|---|---|
| caddy | TLS; `/webhooks/*` dan `/readyz` → api, `/media/*` → foto publik, lainnya → web. `/api/*` → api baru dibuka saat pengerjaan Flutter dimulai (timpa `X-Client-IP`, badan maks 6 MB) |
| web | SvelteKit adapter-node |
| api | FastAPI (uvicorn, 2 worker) |
| jobs | image api, `python -m app.jobs`, satu instance |

Volume: database, upload publik, upload privat. Non-root, `restart: unless-stopped`, log `json-file` `max-size=10m`, `max-file=5`.

Healthcheck: api memakai `/readyz`; jobs memakai `python -m app.cli healthcheck-jobs`.

## Rahasia
File env di server (mode 600), tidak masuk git. `DATA_ENCRYPTION_KEYS`, `NIK_HMAC_KEY`, dan kunci backup disimpan juga di pengelola password di luar server.

## Zona waktu
`TZ=Asia/Jakarta` di container untuk log; data tetap UTC.

## Deploy
CI membangun image `forbis-api:<sha>` dan `forbis-web:<sha>`. `deploy/deploy.sh <sha>`:
1. Hentikan jobs.
2. Snapshot `sqlite3 .backup` ke `var/backups/pre-<sha>.db`, cek `integrity_check`, simpan 7 hari.
3. Migrasi dengan image baru. Menambah kolom atau tabel boleh saat api hidup; membangun ulang tabel, menghapus kolom, atau menambah `NOT NULL` wajib mode pemeliharaan dan api dihentikan.
4. Nyalakan, tunggu `/readyz` 200.
5. Gagal: kembali ke image lama bila skema hanya bertambah; selain itu pulihkan snapshot.

Kolom lama baru dihapus satu rilis setelah kode tidak memakainya.

## Backup dan pemulihan
Sasaran: database kehilangan maks 1 menit (Litestream), upload maks 24 jam, pulih maks 2 jam.

- Snapshot harian database dan upload, terenkripsi, 30 hari, object lock sama panjang. Data yang dihapus hilang dari backup paling lama 30 hari.
- Pulih: hentikan api dan jobs → pulihkan DB → `integrity_check` → pulihkan upload → cocokkan tabel `files` dengan isi folder → `alembic upgrade head` → nyalakan → `/readyz` → rekonsiliasi dengan BuatQris dan bank sebelum pembayaran dibuka.
- Uji pulih sebelum rilis lalu tiap bulan, termasuk membuka satu berkas privat.
- `rotate-keys` mengenkripsi ulang kolom dan berkas; backup diambil lebih dulu; kunci lama disimpan sampai diverifikasi.

## Pemantauan dan peringatan
- Log JSON ke stdout, satu baris per permintaan: `request_id, method, path, status, duration_ms`; tanpa data pribadi atau rahasia; disimpan 14 hari.
- Cek uptime dari luar ke `/readyz` tiap menit, dengan notifikasi yang tidak bergantung pada SMTP kita.
- Peringatan masuk tabel `admin_alerts` (satu yang terbuka per kunci), tampil di `/admin`, dan dikirim email.
- Pemicu: tanda tangan webhook gagal, nominal tidak cocok, `needs_refund`, job tidak berdetak 3 selang, email tertua belum terkirim > 15 menit, disk > 80%, backup gagal, lonjakan 5xx.

## Email
SPF, DKIM, dan DMARC (`p=quarantine`) pada domain pengirim sebelum rilis. Coba ulang 1, 5, 30, 120 menit; penolakan permanen (5xx) tidak diulang. Isi `email_outbox` dihapus setelah 30 hari.

## Admin pertama dan darurat
`alembic upgrade head` → `seed` → `create-admin --email --name --role superadmin` → `publish-agreement`. Bila email mati, `admin-session --email` di shell server mencetak sesi admin 15 menit (tercatat di audit log).

## Server
Firewall hanya 80, 443, SSH dengan key; pembaruan keamanan otomatis.

## Target kinerja
p95 API < 300 ms pada data 10.000 produk; halaman publik memenuhi target di `frontend.md`.

## Syarat rilis produksi
- [ ] Daftar "wajib dicek" di `keputusan.md` selesai.
- [ ] Seluruh daftar di `legal/kepatuhan.md` selesai.
- [ ] Rekening platform terpisah dari rekening pribadi.
- [ ] Halaman privasi dan syarat tayang.
- [ ] Uji pulih backup berhasil.
- [ ] Review keamanan (`keamanan.md`) tanpa temuan kritis atau tinggi.
- [ ] Gerbang kualitas di `ui-ux.md` lulus.
- [ ] Satu transaksi asli bernominal kecil sukses sampai pencairan.
