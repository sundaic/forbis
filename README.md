# Forbis

Butuh `uv` (Python 3.13 diurus `uv`), Node 24 atau lebih baru, dan pnpm 11.

```sh
make setup     # pasang dependency, buat .env
make seed      # migrasi database dan data awal
make dev       # web :5173, API :8000 (dokumentasi: /docs), dan proses latar
make types     # bangkitkan ulang klien web setelah API berubah
make check     # semua pemeriksaan CI
```

Admin pertama dan perjanjian (lokal):

```sh
cd backend
uv run python -m app.cli create-admin --email kamu@contoh.id --name Admin   # pindai URI ke aplikasi TOTP
uv run python -m app.cli publish-agreement --allow-draft
```

Data contoh (khusus `ENV=local`, aman dijalankan ulang; kredit foto di `backend/demo/CREDITS.md`):

```sh
cd backend && uv run python -m app.cli seed-demo
```

Akun contoh: pembeli `pembeli@forbis.test`; penjual `penjual.dapur@forbis.test`, `penjual.konveksi@forbis.test`, `penjual.kriya@forbis.test`, `penjual.studio@forbis.test`, `penjual.ilmu@forbis.test`. Masuk di `/masuk` dengan email itu; kode OTP-nya tercetak di terminal API.

Peran admin (`verifikator`, `keuangan`, `superadmin`) dibuat dengan `uv run python -m app.cli create-admin --email <e> --name <n> --role <peran>`; pindai URI yang tercetak ke aplikasi TOTP, lalu masuk lewat `/masuk`.

Kode OTP di lokal tercetak di terminal `make dev`. Deploy: `deploy/` (lihat `docs/operasional.md`).

Perencanaan: `CLAUDE.md` dan `docs/`.
