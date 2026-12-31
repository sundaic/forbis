# Keamanan

## OWASP Top 10:2025
| Risiko | Kendali | Cara dibuktikan |
|---|---|---|
| A01 Broken Access Control | Otorisasi dan cek kepemilikan di backend; milik orang lain 404; default tertutup | Test tiap endpoint: tanpa sesi, peran salah, pemilik lain |
| A02 Security Misconfiguration | Header (CSP, HSTS, nosniff, frame-ancestors), `/docs` FastAPI mati di produksi, debug mati, container non-root | Pemindaian header, review konfigurasi |
| A03 Software Supply Chain Failures | Lockfile, `pip-audit` dan `pnpm audit` di CI, Dependabot, image dan Actions dipatok versinya | CI gagal bila ada temuan tinggi |
| A04 Cryptographic Failures | TLS; NIK dan dokumen identitas dienkripsi; token dan OTP disimpan sebagai hash; kunci di luar DB | Review isi DB dan backup |
| A05 Injection | ORM berparameter, validasi Pydantic, tanpa `{@html}` untuk konten pengguna, header email dibersihkan | Test input berbahaya |
| A06 Insecure Design | State machine, ledger append-only, penahanan pencairan, `kasus.md` | Review desain tiap fitur uang |
| A07 Authentication Failures | OTP dibatasi, sesi bisa dicabut, TOTP admin | Test tebak kode, kode bekas, kode kedaluwarsa |
| A08 Software or Data Integrity Failures | HMAC webhook, idempotensi, hash dokumen perjanjian | Test webhook palsu dan dobel |
| A09 Security Logging and Alerting Failures | Audit log, log terstruktur, peringatan ke admin | Uji bahwa peringatan benar-benar sampai |
| A10 Mishandling of Exceptional Conditions | Gagal tertutup: verifikasi error berarti ditolak; transaksi di-rollback; pesan error tanpa detail internal | Test BuatQris/SMTP/DB gagal |

## Sesi, cookie, dan header
Tidak memakai JWT: token sesi acak 32 byte, database hanya menyimpan SHA-256-nya. Sesi bisa dicabut seketika (ganti role, akun dinonaktifkan, keluar semua perangkat), tanpa kunci tanda tangan atau refresh token. Web menyimpan token di cookie lewat SvelteKit; Flutter menyimpannya di `flutter_secure_storage` (Android Keystore) dan tidak di `SharedPreferences`.

| Hal | Aturan |
|---|---|
| Cookie sesi | `__Host-forbis_session` (lokal: `forbis_session`), `HttpOnly`, `Secure` kecuali lokal, `SameSite=Lax`, `Path=/`, tanpa `Domain` |
| Umur | pengguna 30 hari, diperpanjang saat dipakai, maksimum 180 hari; admin 8 jam, habis bila diam 30 menit, hanya lewat web |
| Tantangan TOTP | sesi `totp_pending`, cookie terpisah, 5 menit |
| Keluar | hapus baris sesi dan cookie |
| CSRF | pengecekan origin SvelteKit dan `SameSite=Lax`; `GET` tidak mengubah data |
| CORS | tidak diaktifkan |
| Cache | halaman dan respons berisi data pribadi `no-store` |

Header dari SvelteKit: CSP (`default-src 'self'`, `img-src 'self' data: https://app.buatqris.site`, `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'none'`, script dengan nonce lewat `kit.csp`), `Strict-Transport-Security` (produksi), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`.

## API publik
- IP asli dibaca dari `X-Client-IP`. Caddy selalu menimpanya untuk permintaan luar; SvelteKit mengisinya lewat jaringan internal. Port API tidak dibuka ke internet selain lewat Caddy.
- Batas per menit: tanpa sesi 300 per IP (satu pesantren bisa berbagi IP), bersesi 100 per pengguna, di luar batas khusus OTP. Batas umum per menit dihitung di memori tiap worker (batas IP berlaku juga untuk permintaan bertoken); OTP, unggah, dan kuota memakai tabel `rate_limits` supaya berlaku lintas worker.
- Kuota per akun: unggah 50/hari, 100 produk aktif per usaha, 5 tiket/hari, 10 laporan/hari, 20 pesan komplain/hari.
- Gambar maks 25 megapiksel, di-encode ulang dengan sisi terpanjang 1600 px. Berkas privat dikirim sebagai `attachment` dengan `nosniff`.
- Badan permintaan maks 6 MB di Caddy.
- CORS tetap mati (aplikasi native tidak membutuhkannya).
- Tanpa certificate pinning dulu: salah rotasi mematikan aplikasi yang sudah terpasang.

## OTP email
- 6 digit acak kriptografis, berlaku 10 menit, sekali pakai, disimpan sebagai HMAC.
- Kirim ulang tiap 60 detik. Maks 5 per jam per pasangan email+IP, 20 per jam per email, 100 per jam per IP (supaya orang lain tidak bisa mengunci akun).
- Maks 3 kode terakhir yang belum kedaluwarsa berlaku; 10 kali salah gabungan menghanguskan semuanya.
- Kode terikat tujuan dan, selain masuk, terikat pengguna.
- Ganti email butuh kode dari email lama dan baru; email lama diberi tahu.
- Admin: setelah OTP wajib TOTP (5 salah per 15 menit, langkah waktu tidak boleh dipakai ulang). `totp_secret` dienkripsi.
- Sesi dibuat baru setelah verifikasi.
- Akibat: keamanan akun bergantung pada email. Karena itu aksi uang diberi penahanan 72 jam dan pemberitahuan.

## Kunci enkripsi
- `MultiFernet` dengan daftar kunci; `rotate-keys` mengenkripsi ulang. Mengganti secret saat insiden tidak boleh membuang kunci lama sebelum enkripsi ulang selesai.
- `NIK_HMAC_KEY` terpisah dan tetap (dipakai indeks unik).
- Salinan kunci disimpan di pengelola password di luar server; latihan pulih wajib membuka satu berkas terenkripsi.

## Backup
Bucket privat, terenkripsi, ber-versi atau object lock, dengan kredensial tulis yang tidak bisa menghapus versi. Snapshot harian dienkripsi dengan kunci publik yang pasangan privatnya tidak ada di server.

## Klasifikasi data
| Tingkat | Data | Perlakuan |
|---|---|---|
| Sangat rahasia | NIK, foto KTP, swafoto, secret | Enkripsi, akses tercatat |
| Rahasia | rekening, alamat, HP, data alumni, bukti bayar | Hanya pemilik dan admin terkait |
| Publik | profil usaha, produk, WhatsApp usaha (dengan persetujuan), laporan infaq | Bebas |

## Insiden
Matikan pembayaran atau aktifkan mode pemeliharaan, cabut sesi, ganti secret, simpan log, telusuri. Kegagalan pelindungan data: beri tahu pemilik data dan lembaga secara tertulis maks 3×24 jam (`legal/kepatuhan.md`).

## Sebelum rilis
Jalankan review keamanan atas kode, pemindaian dependensi, dan uji akses silang antar akun. Temuan kritis atau tinggi harus nol.
