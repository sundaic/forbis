# Acuan Scaffold

## Struktur
```
forbis/
  backend/            FastAPI (struktur di backend.md)
  frontend/           SvelteKit (struktur di frontend.md)
  deploy/             Dockerfile, compose.yml, Caddyfile   (Fase 6)
  .github/workflows/ci.yml
  Makefile  .env.example  .gitignore  README.md  CLAUDE.md  docs/
  var/                database dan upload lokal, tidak masuk git
```

## Alat
Python 3.13 dengan `uv` (belum terpasang di mesin dev), Node 26 dengan pnpm 11. Versi pustaka dikunci lockfile.

- Backend: fastapi, uvicorn, pydantic-settings, sqlalchemy, alembic, httpx, cryptography, pyotp, pillow, python-multipart, fpdf2, tzdata. Dev: pytest, pytest-cov, ruff, mypy, pip-audit.
- Frontend: SvelteKit 3, TypeScript, Tailwind 4, shadcn-svelte, `@hey-api/openapi-ts` (`openapi-typescript` sudah tidak dirawat). Three.js untuk hero beranda. Tanpa superforms/Zod. Playwright belum dipasang.
- `@lucide/svelte` dikunci: 1.97.0 terbit dalam keadaan rusak.

## Environment
Wajib kosong berarti gagal start.

| Variabel | Lokal | Catatan |
|---|---|---|
| `ENV` | `local` | `local`/`staging`/`production`; produksi mematikan `/docs` |
| `DATABASE_URL` | kosong | bawaan `var/forbis.db` di akar repo |
| `PUBLIC_BASE_URL` | `http://localhost:5173` | tautan email dan `callback_url` |
| `MEDIA_DIR`, `PRIVATE_DIR` | `../var/media`, `../var/private` | |
| `DATA_ENCRYPTION_KEYS` | wajib | Fernet, dipisah koma; yang pertama dipakai menulis |
| `NIK_HMAC_KEY`, `OTP_HMAC_KEY` | wajib | 32 byte hex; `NIK_HMAC_KEY` tidak boleh diganti |
| `EMAIL_BACKEND` | `console` | `console`/`smtp` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | kosong | wajib bila `smtp` |
| `ADMIN_ALERT_EMAIL` | wajib | |
| `LEGAL_ENTITY_NAME`, `LEGAL_ENTITY_ADDRESS`, `LEGAL_NIB`, `LEGAL_SIGNER_NAME`, `LEGAL_SIGNER_TITLE`, `INFAQ_RECIPIENT`, `CONTACT_EMAIL`, `CONTACT_WHATSAPP`, `COURT_REGION` | contoh | mengisi perjanjian |
| `DPO_NAME`, `DPO_EMAIL`, `FOREIGN_PROVIDERS` | contoh | mengisi kebijakan privasi |
| `BUATQRIS_BASE_URL`, `BUATQRIS_ACCOUNT_ID`, `BUATQRIS_SECRET_TOKEN`, `BUATQRIS_SIGNING_SECRET` | kosong sampai Fase 4 | |
| `BUATQRIS_FEE_BY`, `BUATQRIS_TEST` | `buyer`, `true` | produksi wajib `user`, `false` (dipaksa saat start) |
| `API_URL` (web) | `http://127.0.0.1:8000` | hanya server SvelteKit |
| `ORIGIN`, `BODY_SIZE_LIMIT=6M`, `ADDRESS_HEADER=X-Forwarded-For`, `XFF_DEPTH=1` (web) | produksi | |

## Perintah
| `make` | Isi |
|---|---|
| `setup` | `uv sync`, `pnpm install`, salin `.env`, buat kunci |
| `migrate` | `alembic upgrade head` |
| `seed` | `python -m app.cli seed` (aman diulang) |
| `dev` | uvicorn `:8000`, `pnpm dev` `:5173`, `python -m app.jobs` |
| `check` | semua langkah CI (`check-backend`, `check-types`, `check-web`) |
| `types` | dump OpenAPI lalu `openapi-ts` ke `frontend/src/lib/api/` |

CLI: `seed`, `create-admin --email --name --role` (idempoten; mencetak URI TOTP sekali; juga mendaftarkan TOTP admin yang dibuat lewat API), `admin-session --email` (darurat), `healthcheck-jobs`, `reset-totp --email`, `publish-agreement --version` (menolak bila ada isian kosong), `rotate-keys`, `dump-openapi`.

## CI
| Job | Langkah |
|---|---|
| backend | `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy app`, `pytest --cov=app --cov-fail-under=80` |
| migrasi | database kosong `alembic upgrade head`, `alembic check` |
| tipe | `make types`, `git diff --exit-code` |
| frontend | `pnpm install --frozen-lockfile`, `svelte-check`, `eslint`, `prettier --check`, `vitest run`, `build` |
| audit | `pip-audit`, `pnpm audit --audit-level=high` |

Job `e2e` (api, web, Playwright, BuatQris palsu, email ke file) mulai Fase 1, diperluas tiap fase. Actions dipatok ke SHA. Job `image` membangun dan menandai image dengan SHA (Fase 6). Migrasi juga diuji dari revisi rilis sebelumnya dengan data contoh.

## Alat test
`time-machine` untuk tenggat, sesi, dan OTP; kasus balapan memakai dua koneksi; job diuji dengan `python -m app.jobs --once`.

## Dokumen legal di aplikasi
`docs/legal/` adalah draf. Fase 1 menyalinnya ke `backend/app/legal/{terms,privacy,agreement}.md`, yang menjadi sumber tayang: versi dari baris `Versi:`, isian diganti dari env, nomor perjanjian `FRB/{versi}/{business_id}`. `GET me` mengembalikan `pending_consents`.

## Seed
Kategori: Makanan, Fashion, Jasa, Pendidikan, Lainnya. Tarif infaq (500), auto-selesai (kurir 168 jam, lainnya 72), dan penahanan (72 jam) adalah konstanta di kode karena terikat teks legal; bukan pengaturan. Pengaturan:

| Kunci | Bawaan |
|---|---|
| `order_deadline_hours` | `{"diajukan":72,"ditawarkan":48,"menunggu_bayar":24}` |
| `qris_fee_estimate_bps`, `payout_bank_fee_estimate` | diisi sebelum rilis |
| `min_order_amount`, `max_order_amount` | 1000, 5000000 |
| `max_open_orders_per_buyer` | 10 |
| `payments_enabled`, `maintenance_mode` | true, false |
| `min_app_version` | kosong |
| `holidays` | [] (hari libur nasional untuk hitungan hari kerja) |

## Token desain
```css
:root {
  --background: #FBF9F4;  --foreground: #1C2420;
  --card: #FFFFFF;        --card-foreground: #1C2420;
  --popover: #FFFFFF;     --popover-foreground: #1C2420;
  --primary: #0F6B4F;     --primary-foreground: #FFFFFF;
  --secondary: #EDE8DC;   --secondary-foreground: #1C2420;
  --muted: #EFEBE2;       --muted-foreground: #56615B;
  --accent: #EFEBE2;      --accent-foreground: #1C2420;  /* hover shadcn */
  --gold: #C9A227;        /* emas: hiasan */
  --destructive: #B42318; --destructive-foreground: #FFFFFF;
  --warning: #F5E6B3;     --warning-foreground: #7A5C00;
  --border: #E3DED2;      --input: #857F72;  --ring: #0F6B4F;  /* tepi input butuh 3:1 */
  --radius: 0.75rem;
}
```
Dipetakan lewat `@theme inline`; kontrasnya diuji `theme.spec.ts`. Font Plus Jakarta Sans dari `@fontsource-variable` (ikut dibundel, tanpa CDN); Amiri ditambahkan saat ada teks Arab.

## Template email
`otp`, `mitra_perlu_perbaikan`, `mitra_ditolak`, `mitra_disetujui`, `perjanjian_selesai`, `admin_mitra_baru`, `pengingat_draf`. Template order, uang, dan tiket menyusul di fasenya. Bahasa Indonesia, teks dan HTML.

## Fase 0: selesai bila
- [x] `git init`, struktur, `Makefile`, `.env.example`, `.gitignore`.
- [x] Backend: settings, koneksi DB dengan PRAGMA, `UTCDateTime`, format error, `X-Request-ID`, `operationId` stabil, `healthz`, migrasi kosong, satu test.
- [x] Frontend: token desain, layout responsif, `server/api.ts`, tipe dari OpenAPI.
- [ ] Tampilan beranda, bayar, dan wizard di ponsel, tablet, laptop disetujui (kini halaman asli, bukan prototipe).
- [ ] `make check` dan CI hijau.

## Fase 1: urutan
1. Migrasi tabel akun, mitra, `files`, `settings`, `rate_limits`, `job_state`, `admin_alerts`, `email_outbox`, `audit_logs`. 2. OTP dan sesi. 3. Wizard dan upload terenkripsi. 4. Login admin TOTP dan review. 5. Perjanjian (satu versi, tanda tangan dua pihak, PDF).

## Sengaja ditunda
| Ditunda | Ke |
|---|---|
| Tiket Bantuan dan ekspor data (sementara tampilkan kontak) | Fase 5 |
| Alur versi perjanjian baru, unggah e-Meterai | Fase 6 |
| Compose, Caddy, TLS, Litestream | Fase 6 |
| Pengingat NIB | Fase 3 |
| Order digital | V2 |
