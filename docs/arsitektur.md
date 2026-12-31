# Arsitektur

```mermaid
flowchart LR
    B[Browser] --> C[Caddy TLS]
    C --> S[SvelteKit SSR]
    F[Flutter Android] --> C
    C -- api dan webhook --> A[FastAPI]
    S --> A
    A --> D[(SQLite)]
    J[Jobs] --> D
    A --> Q[BuatQris]
    J --> Q
    A --> M[SMTP]
    J --> M
```

## Pilihan
| Area | Pilihan | Alasan |
|---|---|---|
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2 (sync), Alembic, `uv` | SQLite tidak diuntungkan async |
| Database | SQLite (WAL) | Satu server, beban awal kecil |
| Frontend | SvelteKit, Svelte 5, TypeScript strict, Tailwind 4, shadcn-svelte, `pnpm` | SSR untuk SEO dan pratinjau tautan |
| Kontrak API | OpenAPI dari FastAPI, tipe TS dibangkitkan otomatis | Tidak ada tipe ganda yang melenceng |
| Sesi | Token acak tersimpan di DB, cookie di SvelteKit | Bisa dicabut kapan saja |
| Deploy | Docker Compose, satu VPS | Cukup dan mudah direproduksi |

Versi pustaka: stabil terbaru saat proyek dibuat, dikunci lewat lockfile.

## Batas kepercayaan
- Browser hanya bicara ke SvelteKit. Aplikasi Flutter memanggil `https://<domain>/api/v1` langsung.
- API diperlakukan sebagai publik sejak awal: tidak ada aturan bisnis atau pemeriksaan yang hanya ada di SvelteKit. Rute Caddy ke `/api/*` dibuka saat aplikasi Flutter mulai dikerjakan.
- Otorisasi ditegakkan di FastAPI; guard di frontend hanya untuk tampilan.
- Data dari browser dan BuatQris divalidasi sebelum dipakai.

## Kapan arsitektur diubah
| Tanda | Tindakan |
|---|---|
| `database is locked` berulang, atau butuh lebih dari satu server | PostgreSQL |
| Gambar memenuhi disk | Object storage |
| Pencarian katalog lambat | SQLite FTS5 |
| Pencairan manual memakan waktu | Gateway dengan split payment/disbursement |

## Dokumen lain
`backend.md`, `pembayaran.md`, `frontend.md`, `operasional.md`, `roadmap.md`.
