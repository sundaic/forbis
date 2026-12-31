# Backend

Skema di `database.md`, kontrak di `api.md`, uang di `pembayaran.md`.

## Struktur (per fitur)
```
backend/
  app/
    main.py            app factory, middleware, error handler
    core/              config, db, time, security, crypto, errors, email, uploads
    auth/              router, schemas, service, models
    business/          pendaftaran, review, perjanjian
    catalog/           kategori, produk, gambar
    order/             order dan state machine
    payment/           buatqris.py, webhook, service
    ledger/            entri, saldo, payout, rekonsiliasi, penyaluran
    support/           komplain, laporan, tiket
    admin/             router admin, audit log
    jobs.py  cli.py
  migrations/  tests/  pyproject.toml
```
Lapisan: `router` (tipis) → `service` (aturan dan transaksi) → SQLAlchemy sync. Tanpa lapisan repository. Modul dibuat saat fasenya tiba.

## Konvensi
- Identifier kode, tabel, kolom berbahasa Inggris; nilai status sesuai `database.md`; teks pengguna bahasa Indonesia.
- Uang integer rupiah. `infaq = subtotal * infaq_rate_bps // 10000`.
- Settings lewat `pydantic-settings`; variabel wajib kosong berarti gagal start.
- Setiap endpoint punya `response_model`.

## Waktu (WIB)
- Simpan UTC lewat `UTCDateTime`.
- Aturan harian, mingguan, dan batas tanggal dihitung di `ZoneInfo("Asia/Jakarta")` (`core/time.py`).
- API mengirim `+07:00`; frontend memformat `Asia/Jakarta` dengan label "WIB".
- "3 hari" berarti 72 jam. "Hari kerja" berarti Senin sampai Jumat di luar `holidays`.
- Test dijalankan dengan `TZ=UTC`.

## Keamanan
Aturan OTP, kunci, dan OWASP di `keamanan.md`.
- Token sesi 32 byte acak, DB menyimpan hash. Pengguna 30 hari, admin 8 jam setelah TOTP.
- API melayani web dan Flutter; aturan bisnis hanya di sini. IP dibaca dari `X-Client-IP` (`keamanan.md`), lokal tanpa header memakai alamat koneksi.
- Upload maks 5 MB, di-encode ulang (EXIF terbuang), nama acak. Identitas dan bukti: terenkripsi di `PRIVATE_DIR`, tidak pernah di bawah `/media`.
- Rekening, alamat, data alumni, dan nomor pembeli tidak pernah tampil publik.

## Jobs (`python -m app.jobs`, satu proses)
| Tugas | Selang | Fase |
|---|---|---|
| Kirim `email_outbox` (maks 5 percobaan) | 10 detik | 1 |
| Hapus sesi, OTP, percobaan login lama; pengingat draf sekali | harian | 1 |
| Hapus identitas pendaftar tidak aktif setelah 90 hari; log keamanan 1 tahun; berkas yatim | harian | 1 |
| Batalkan order lewat batas (cek pembayaran dulu); pengingat | 15 menit | 3 |
| Selesaikan otomatis order `dikirim` tanpa komplain | 1 jam | 3 |
| Pengingat NIB 30 dan 7 hari | harian | 3 |
| Cek pembayaran `pending` dan yang baru kedaluwarsa | 5 menit | 4 |
| Peringatan: `dibayar` > 7 hari, refund mendekati batas, komplain tanpa tanggapan | harian | 5 |
| Peringatan tenggat tiket | 1 jam | 5 |
| Tenggat versi perjanjian | harian | 6 |

Tiap tugas mengunci diri di `job_state` (`locked_until` = dua selang) dan mencatat detak, supaya dua proses tidak bekerja ganda. Job harian juga menghapus `rate_limits` lama, berkas yang tidak dirujuk, dan menjalankan `wal_checkpoint(TRUNCATE)`; identitas mitra yang pernah aktif dihapus 5 tahun setelah `berakhir`.

Semua aman diulang. OTP dikirim langsung setelah commit, isinya tidak disimpan. Email lain ditulis ke `email_outbox` dalam transaksi kejadiannya.

## Test
pytest dengan SQLite file sementara dan migrasi sungguhan; BuatQris dipalsukan. Cakupan 80%. Kasus wajib di `kasus.md`; minimal: semua transisi (termasuk bersamaan), akses silang antar akun, OTP dan TOTP, webhook, dan jumlah ledger setelah tiap kejadian uang.
