# Roadmap

Status: **backend fase 0 sampai 6 dan halaman web fase 0 sampai 5 sudah dibangun**; deploy web, Playwright, dan uji pengguna belum. Berurutan; tiap fase selesai bila kriterianya lulus beserta test-nya, termasuk kasus terkait di `kasus.md`. Fase di bawah adalah pecahan MVP; isi V2 dan V3 ada di `fitur.md`.

| Fase | Isi | Selesai bila |
|---|---|---|
| 0. Fondasi | Daftar di `scaffold.md` | `make check` dan CI hijau, prototipe disetujui |
| 1. Akun dan mitra | OTP, sesi, wizard mitra, NIB, enkripsi identitas, review admin + TOTP, perjanjian, audit log | Pembeli daftar dalam satu layar; mitra bisa direview, tanda tangan, dan aktif |
| 2. Katalog | Kategori, produk, upload foto, halaman publik, pencarian, SEO | Pengunjung menemukan produk di ponsel |
| 3. Order | State machine, penawaran, batas waktu, email, tombol WhatsApp | Order sampai `menunggu_bayar` dan batal otomatis bekerja |
| 4. Pembayaran sandbox | QR, webhook, job pengecekan, halaman bayar | Bayar sandbox mengubah order jadi `dibayar`, termasuk saat webhook hilang |
| 5. Uang keluar | Saldo, pencairan, komplain, refund, konfirmasi manual, laporan, tiket Bantuan, infaq, rekonsiliasi, saklar admin | Selisih rekonsiliasi nol pada skenario uji |
| 6. Rilis | Compose dan TLS, versi perjanjian, backup, pemantauan, review keamanan, privasi dan syarat, uji coba beberapa penjual | Semua syarat rilis di `operasional.md` tercentang |

Ledger entri "lunas" dibuat sejak fase 4, supaya tidak ada pembayaran tanpa catatan.
