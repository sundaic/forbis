# Forbis

Katalog dan transaksi usaha (produk/jasa) alumni santri pesantren, nantinya juga UMKM umum. Platform gratis; 5% dari nilai barang/jasa disalurkan sebagai infaq/wakaf.

Status: backend (`backend/`) selesai dan teruji; halaman web (`frontend/`) untuk publik, pembeli, penjual, dan admin sudah dibangun; deploy web dan Playwright belum. Ikuti `docs/frontend.md` dan `docs/roadmap.md`.

Perintah: `make setup`, `make seed`, `make dev`, `make jobs`, `make check`. Admin pertama: `cd backend && uv run python -m app.cli create-admin --email <e> --name <n>`, lalu `publish-agreement --allow-draft` (lokal).

## Dokumen
| File | Isi | Baca saat |
|---|---|---|
| `docs/alur-bisnis.md` | peran, status order, pembagian uang | mengubah perilaku |
| `docs/registrasi.md` | daftar pembeli, mitra, tanda tangan | auth dan onboarding |
| `docs/legal/perjanjian-kemitraan.md` | perjanjian mitra (draf) | fitur perjanjian |
| `docs/legal/syarat-ketentuan.md` | syarat pengguna (draf) | mengubah perilaku order atau refund |
| `docs/legal/kebijakan-privasi.md` | privasi (draf) | menambah atau mengubah data pribadi |
| `docs/legal/kepatuhan.md` | izin, PDP, kewajiban jadi fitur | sebelum rilis |
| `docs/syariah.md` | akad, larangan, adab | fitur transaksi dan konten |
| `docs/keamanan.md` | OWASP, OTP, klasifikasi data | setiap perubahan |
| `docs/ui-ux.md` | arah desain, token, layar, gerbang kualitas | kerja frontend |
|`docs/karakter-3d.md`|pemeran maskot, pasar 3D, anggaran performa, adab|kerja 3D dan animasi|
| `docs/fitur.md` | semua fitur dan fasenya | menentukan cakupan |
| `docs/kasus.md` | kasus khusus dan penanganannya | sebelum coding dan menulis test |
| `docs/arsitektur.md` | stack, batas kepercayaan | menambah komponen |
| `docs/scaffold.md` | struktur repo, env, perintah, CI, seed, token, Fase 0-1 | **mulai dari sini saat membangun** |
| `docs/database.md` | tabel, status, transisi | model dan migrasi |
| `docs/api.md` | format, role, hak akses, semua endpoint | backend dan frontend |
| `docs/backend.md` | struktur, konvensi, jobs, test | kerja backend |
| `docs/pembayaran.md` | BuatQris, webhook, ledger | apa pun soal uang |
| `docs/frontend.md` | rute, form, keamanan, desain | kerja frontend |
| `docs/operasional.md` | deploy, backup, syarat rilis | deploy |
| `docs/keputusan.md` | hal yang belum diputuskan | sebelum mengerjakan fitur terkait |

## Aturan tetap
- Uang integer rupiah, tidak pernah float.
- Harga, total, dan infaq dihitung di backend. Tarif disalin ke order saat dibuat.
- Ledger dan riwayat status append-only; koreksi lewat baris baru.
- Perpindahan status hanya lewat state machine, dengan update bersyarat.
- Lunas hanya dari webhook bertanda tangan valid atau `api_check_status`; satu-satunya pengecualian adalah konfirmasi manual admin yang diaudit (`docs/pembayaran.md`).
- Rahasia hanya di env backend; tidak masuk repo atau log.
- Otorisasi dicek di backend untuk setiap data milik pengguna.
- Perubahan skema hanya lewat migrasi Alembic.
- Kontrak API berasal dari OpenAPI; jangan menulis tipe respons manual di frontend.
- API dipakai web dan Flutter: aturan bisnis hanya di FastAPI; `/api/v1` hanya boleh berubah secara aditif setelah dirilis.
- Identifier kode bahasa Inggris, teks antarmuka bahasa Indonesia.
- Waktu disimpan UTC; dihitung dan ditampilkan dalam WIB (`Asia/Jakarta`).
- Kendali OWASP Top 10:2025 di `docs/keamanan.md` berlaku untuk tiap fitur.
- Tidak ada riba, dark pattern, atau klaim halal tanpa sertifikat.
- Data identitas penjual selalu terenkripsi dan aksesnya dicatat.
- `BUATQRIS_FEE_BY=buyer` hanya untuk testing.

Bila perilaku berubah, perbarui dokumennya di perubahan yang sama.
