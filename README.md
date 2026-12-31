# Forbis

Butuh `uv` (Python 3.13 diurus `uv`).

```sh
make setup     # pasang dependency, buat .env
make seed      # migrasi database dan data awal
make dev       # API di http://localhost:8000 (dokumentasi: /docs)
make jobs      # proses latar (email, tenggat, cek pembayaran)
make check     # semua pemeriksaan CI
```

Admin pertama dan perjanjian (lokal):

```sh
cd backend
uv run python -m app.cli create-admin --email kamu@contoh.id --name Admin   # pindai URI ke aplikasi TOTP
uv run python -m app.cli publish-agreement --allow-draft
```

Kode OTP di lokal tercetak di terminal `make dev`. Deploy: `deploy/` (lihat `docs/operasional.md`).

Perencanaan: `CLAUDE.md` dan `docs/`.
