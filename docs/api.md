# Kontrak API

Prefix `/api/v1`. Klien: web (lewat server SvelteKit) dan Flutter Android (langsung). Autentikasi selalu `Authorization: Bearer`. Sesi, cookie, dan header ada di `keamanan.md`.

## Aturan untuk semua klien
- Header `X-Client: web|android` dan `X-App-Version`; `X-Request-ID` opsional dan dikembalikan di respons.
- Klien bertindak berdasarkan `error.code`, bukan teks `message`.
- Di `/api/v1` perubahan hanya menambah. Menghapus atau mengubah arti field, tipe, atau path berarti `/api/v2`; v1 tetap hidup selama masih ada aplikasi lama.
- Klien harus mengabaikan field baru dan menampilkan nilai enum yang tidak dikenal sebagai "lainnya".
- Permintaan ber-`Authorization` dari `X-Client: android` dengan versi di bawah `min_app_version` mendapat 426 `UPGRADE_REQUIRED`; `public/config` selalu bisa diakses.
- URL gambar dan unduhan dikirim absolut.
- Aman diulang saat jaringan putus: order memakai `client_key`, pembayaran memakai ulang QR aktif, dan aksi status yang sudah dilakukan oleh pelaku yang sama mengembalikan 200 dengan keadaan sekarang.
- `operationId` stabil (`orders_create`), semua respons bertipe, supaya klien Dart bisa dibangkitkan dari OpenAPI.
- Tidak ada secret di dalam APK.

## Bentuk respons
- Sukses: `{"data": ..., "meta": null}`; daftar: `meta = {"page","per_page","total"}` (`per_page` bawaan 20, maks 100).
- Gagal: `{"error": {"code","message","details"}}`. Untuk 422, `details = {"field": ["pesan"]}`.
- Waktu ISO 8601 `+07:00`.
- Daftar menerima `?page&per_page&q&status&sort` sejauh relevan; `sort` hanya dari daftar yang diizinkan.
- Kecuali `GET products`, yang memakai `?cursor&limit` dengan `meta = {"next_cursor"}` untuk gulir tanpa duplikat.
- Skema respons tiap endpoint ditetapkan sebagai model Pydantic saat fasenya dibangun; OpenAPI menjadi acuan.

| Kode | HTTP |
|---|---|
| `VALIDATION_ERROR` | 422 |
| `UNAUTHENTICATED`, `OTP_INVALID`, `OTP_EXPIRED`, `TOTP_INVALID` | 401 |
| `FORBIDDEN`, `ACCOUNT_DISABLED` | 403 |
| `NOT_FOUND` | 404 |
| `METHOD_NOT_ALLOWED` | 405 |
| `INTERNAL_ERROR` | 500 |
| `CONFLICT`, `AGREEMENT_VERSION_CHANGED`, `NIK_ALREADY_REGISTERED`, `ACCOUNT_HAS_OBLIGATIONS`, `PAYMENTS_DISABLED`, `IN_USE`, `LAST_SUPERADMIN` | 409 |
| `FILE_TOO_LARGE` | 413 |
| `AGREEMENT_NOT_ACCEPTED`, `PAYOUT_HELD`, `RECONCILIATION_REQUIRED` | 409 |
| `SERVICE_BUSY` (dengan `Retry-After`) | 503 |
| `UPGRADE_REQUIRED` | 426 |
| `RATE_LIMITED` (dengan `Retry-After`) | 429 |
| `PROVIDER_ERROR` | 502 |
| `MAINTENANCE` | 503 |

## Role
| Role | Siapa |
|---|---|
| `user` | pembeli; menjadi mitra bila punya usaha (haknya mengikuti status usaha) |
| `verifikator` | admin verifikasi dan moderasi |
| `keuangan` | admin uang |
| `superadmin` | semua hak, termasuk mengelola admin dan pengaturan |

Satu akun satu role. Hak tiap role ditulis di kode (satu peta izin), bukan tabel yang bisa diedit. Semua role admin wajib TOTP.

| Area admin | verifikator | keuangan | superadmin |
|---|---|---|---|
| Review mitra, data identitas | ya | tidak | ya |
| Produk, kategori, laporan, tiket | ya | tidak | ya |
| Putusan komplain | ya | tidak | ya |
| Lihat pesanan | ya | ya | ya |
| Refund, pencairan, penyaluran, rekonsiliasi, koreksi ledger, konfirmasi manual, ekspor | tidak | ya | ya |
| Pengguna, role, pengaturan, tanda tangan perjanjian, audit log | tidak | tidak | ya |

## Hak akses lain
| Siapa | Boleh |
|---|---|
| Tanpa sesi | `auth/otp/*`, `auth/totp/verify`, katalog aktif, `categories`, `infaq`, `public/config`, webhook, `healthz` |
| Pengguna masuk | `me`, tiket, laporan, order sendiri, pendaftaran mitra sendiri |
| Mitra `draf`, `perlu_perbaikan`, `ditolak` | tulis dan kirim wizard |
| Mitra `menunggu_review` | baca wizard |
| Mitra `menunggu_ttd` | baca dan tanda tangan perjanjian |
| Mitra `aktif` | usaha, produk, penjualan, saldo, rekening, tutup usaha |
| Mitra `ditangguhkan` | baca; pesan komplain |

Data milik orang lain selalu 404. Role tidak cukup: 403. Admin tidak melewati cek kepemilikan di `/me/*`.

Akun admin terpisah: tidak bisa memesan atau mendaftar mitra, dan akun yang pernah membeli atau punya usaha tidak bisa dijadikan admin. Dengan begitu admin tidak pernah memutus perkaranya sendiri.

## Auth dan akun (Fase 1)
| Method dan path | Isi |
|---|---|
| `POST auth/otp/request` | `{email, name?, phone?}` → `{expires_in: 600, retry_after: 60}`; jawaban selalu sama |
| `POST auth/otp/verify` | `{email, code, device_name?, terms_version, privacy_version}` → `{token, expires_at, user}`; akun baru mencatat persetujuan; admin: `{totp_required: true, challenge}` |
| `GET me/sessions`, `DELETE me/sessions/{id}` | daftar perangkat dan cabut |
| `POST auth/totp/verify` | `{challenge, code}` → sesi admin |
| `POST auth/logout`, `POST auth/logout-all` | |
| `GET me` | `{id, name, email, phone, role, business: {id, status} atau null}` |
| `PATCH me` | `{name?, phone?, address?, city?, postal_code?}`; `role` dan `email` ditolak |
| `POST me/otp` | `{purpose: agreement_sign\|bank_change}` |
| `POST me/email/request` | `{new_email}` → `{expires_in: 600}`; kode dikirim ke email lama dan baru, tidak pernah dikembalikan |
| `POST me/email/confirm` | `{old_code, new_code}` → `{user}`; semua sesi dicabut, pencairan ditahan 72 jam |
| `DELETE me` | 409 bila masih ada kewajiban; selain itu anonimkan |
| `GET legal/{terms\|privacy}` | publik: `{version, content}` |
| `POST me/consents` | setujui versi baru: `{document, version}` |
| `POST files` | multipart `kind` (ktp/selfie/logo/produk/bukti/lampiran), `file` → `{file_id}` |
| `GET files/{id}` | berkas privat: pemilik, pihak order terkait, mitra penerima pencairan, atau admin sesuai role (tercatat) |

## Pendaftaran mitra (Fase 1)
| Method dan path | Isi |
|---|---|
| `GET me/business/application` | seluruh isian, status, `review_notes` (NIK disamarkan) |
| `PUT me/business/application/identity` | `legal_name, nik, birth_place, birth_date, address, ktp_file_id, selfie_file_id` |
| `PUT me/business/application/alumni` | `pesantren, batch_year, reference_name, reference_phone` |
| `PUT me/business/application/business` | `name, category_id, description, city, whatsapp, nib?, halal_cert_no?, logo_file_id?` |
| `PUT me/business/application/bank` | `bank_name, bank_account, bank_holder` (hanya sebelum aktif) |
| `DELETE me/business/application` | hapus pendaftaran `draf`/`ditolak` beserta berkasnya |
| `POST me/business/application/submit` | `{declarations: true, terms_version, privacy_version}` |
| `GET me/business/agreement` | `{version_id, version, sha256, content_html, signatures, download_url}` |
| `POST me/business/agreement/sign` | `{version_id, signed_name, checklist: ["infaq","pencairan","terlarang","sanksi"], otp_code}` |
| `GET me/business/agreement/file` | unduh, `Cache-Control: private, no-store` |

`PUT` pertama membuat usaha `draf`. Berkas identitas hanya bisa dipakai pengunggahnya.

## Admin: mitra, pengguna, role (Fase 1)
| Method dan path | Role | Isi |
|---|---|---|
| `GET admin/businesses`, `GET admin/businesses/{id}` | verifikator | tanpa data identitas |
| `GET admin/businesses/{id}/identity`, `GET .../identity/files/{ktp\|selfie}` | verifikator | tercatat, `no-store` |
| `POST admin/businesses/{id}/revise` | verifikator | `{notes: {"identity": "..."}}` |
| `POST admin/businesses/{id}/approve` | verifikator | `{alumni_verified}` |
| `POST admin/businesses/{id}/reject`, `/suspend`, `/unsuspend` | verifikator | `{reason}` |
| `POST admin/businesses/{id}/verify-nib` | verifikator | |
| `POST admin/businesses/{id}/countersign` | superadmin | `{version_id, signed_name, otp_code}` |
| `GET admin/users`, `GET admin/users/{id}` | superadmin | |
| `POST admin/users` | superadmin | buat admin: `{name, email, phone, role}`; TOTP didaftarkan lewat CLI |
| `PATCH admin/users/{id}/role` | superadmin | `{role, reason}`; tidak untuk diri sendiri; superadmin terakhir tidak bisa diturunkan; sesi target dicabut |
| `POST admin/users/{id}/disable`, `/enable`, `/change-email` | superadmin | alasan wajib |
| `PATCH admin/users/{id}` | superadmin | `{name?, phone?, reason}` |
| `POST admin/users/{id}/revoke-sessions`, `/anonymize` | superadmin | `{reason}`; anonimkan hanya bila tanpa kewajiban |
| `PATCH admin/businesses/{id}` | verifikator | koreksi nama, deskripsi, kategori; `{reason}` |
| `PATCH admin/businesses/{id}/identity` | verifikator | perbaikan data identitas setelah aktif, dengan `{reason}` |
| `GET admin/dashboard` | semua admin | jumlah antrean sesuai role |
| `GET admin/audit-logs` | superadmin | baca saja |

## Katalog (Fase 2)
| Method dan path | Role | Isi |
|---|---|---|
| `GET categories`, `GET products`, `GET products/{slug}`, `GET businesses`, `GET businesses/{slug}` | publik | hanya yang aktif |
| `GET public/config` | publik | maintenance, pembayaran aktif, sandbox, tarif, batas, `min_app_version` |
| `GET me/products`, `POST me/products`, `GET me/products/{id}`, `PATCH me/products/{id}`, `DELETE me/products/{id}` | mitra | hapus lunak |
| `POST me/products/{id}/duplicate` | mitra | |
| `POST me/products/{id}/images`, `DELETE me/products/{id}/images/{image_id}`, `PUT me/products/{id}/images/order` | mitra | maks 5 |
| `GET me/business`, `PATCH me/business` | mitra | profil, `logo_file_id`, `is_open`, `nib` |
| `GET me/business/dashboard` | mitra | daftar "perlu tindakan" |
| `GET admin/categories`, `POST admin/categories`, `PATCH admin/categories/{id}`, `DELETE admin/categories/{id}` | verifikator | hapus yang dipakai: `IN_USE` |
| `GET admin/products`, `GET admin/products/{id}`, `POST admin/products/{id}/takedown`, `/restore` | verifikator | `{reason}` |

`GET products` menerima `?q&category&city&kind&min_price&max_price&business&sort&cursor&limit`.

## Order (Fase 3)
| Method dan path | Role | Isi |
|---|---|---|
| `POST orders` | pembeli | `{client_key, items: [{product_id, qty}], delivery_method, recipient_name, recipient_phone, address?, note?}`; satu usaha |
| `GET orders`, `GET orders/{id}`, `PATCH orders/{id}` | pembeli | ubah alamat hanya saat `diajukan` |
| `POST orders/{id}/accept` | pembeli | `{offer_version}` |
| `POST orders/{id}/extend`, `/complete`, `/cancel` | pembeli | |
| `GET me/sales`, `GET me/sales/{id}` | mitra | |
| `POST me/sales/{id}/offer` | mitra | `{items: [{id, price}], shipping_cost, note?}` |
| `POST me/sales/{id}/ship`, `/cancel` | mitra | `{tracking_note?}` / `{reason}` |
| `GET admin/orders`, `GET admin/orders/{id}` | semua admin | |
| `POST admin/orders/{id}/complete`, `/cancel` | verifikator | `{reason}`; `cancel` hanya sebelum dibayar, selebihnya lewat komplain |

## Pembayaran (Fase 4)
| Method dan path | Role | Isi |
|---|---|---|
| `POST orders/{id}/payments`, `POST orders/{id}/check-payment` | pembeli | |
| `GET orders/{id}/payments` | pembeli | status untuk halaman bayar (polling) |
| `POST orders/{id}/payment-proof` | pembeli | multipart `file`, `note?` |
| `POST /webhooks/buatqris` | tanda tangan | di luar prefix |

## Komplain, uang keluar, dukungan (Fase 5)
| Method dan path | Role | Isi |
|---|---|---|
| `POST orders/{id}/dispute`, `POST me/sales/{id}/dispute` | pembeli, mitra | `{reason}` |
| `GET orders/{id}/dispute`, `GET orders/{id}/dispute/messages`, `POST orders/{id}/dispute/messages` | pihak order, admin | lampiran lewat `file_id` |
| `GET me/ledger`, `GET me/payouts/{id}` | mitra | rincian potongan dan bukti transfer |
| `GET admin/payments`, `GET admin/ledger`, `GET admin/payouts/eligible` | keuangan | |
| `POST admin/businesses/{id}/hold`, `/release-hold` | keuangan | tahan pencairan, `{reason}` |
| `PATCH refunds/{id}/destination` | pembeli | rekening tujuan |
| `GET me/balance`, `GET me/payouts`, `PATCH me/business/bank`, `GET me/business/bank/history`, `POST me/business/close` | mitra | ganti rekening perlu `otp_code` |
| `POST reports` | pengguna | `{target_type, target_id, reason}` |
| `GET tickets`, `POST tickets`, `GET tickets/{id}`, `POST tickets/{id}/messages` | pengguna | |
| `GET me/data-export` | pengguna | |
| `GET infaq` | publik | terkumpul, tersalurkan, bukti |
| `GET admin/disputes`, `GET admin/disputes/{id}`, `POST admin/disputes/{id}/decide` | verifikator | `{resolution, fault?, reason}` |
| `GET admin/reports`, `PATCH admin/reports/{id}` | verifikator | |
| `GET admin/tickets`, `GET admin/tickets/{id}`, `POST admin/tickets/{id}/messages`, `PATCH admin/tickets/{id}` | verifikator | |
| `POST admin/orders/{id}/refund` | keuangan | refund setelah `selesai` |
| `GET admin/refunds`, `POST admin/refunds/{id}/process`, `/sent` | keuangan | `sent`: `{bank_fee, proof_file}` |
| `GET admin/payment-proofs`, `POST admin/payment-proofs/{id}/reject`, `POST admin/payments/{id}/confirm-manual` | keuangan | |
| `GET admin/webhook-events`, `PATCH admin/webhook-events/{id}` | keuangan | tandai ditangani |
| `GET admin/payouts`, `POST admin/payouts`, `POST admin/payouts/{id}/sent`, `/failed` | keuangan | |
| `GET admin/disbursements`, `POST admin/disbursements` | keuangan | bukti tampil publik |
| `GET admin/reconciliations`, `POST admin/reconciliations` | keuangan | |
| `GET admin/ledger-adjustments`, `POST admin/ledger-adjustments` | keuangan | |
| `GET admin/export` | keuangan | CSV, tercatat |
| `GET admin/settings`, `PATCH admin/settings` | superadmin | |
| `GET admin/agreements`, `GET admin/agreements/{id}`, `POST admin/agreements/{version_id}/businesses/{business_id}/document` | superadmin | publikasi versi lewat CLI; unggah PDF ber-e-Meterai (Fase 6) |

Data keuangan tidak punya `PUT` atau `DELETE`; koreksi lewat entri baru.

## Endpoint tambahan
| Method dan path | Role | Isi |
|---|---|---|
| `GET orders/{id}/refunds` | pihak order | status refund dan tujuan |
| `POST admin/businesses/{id}/verify-halal`, `POST admin/products/{id}/verify-halal` | verifikator | `{verified, reason?}`; label publik hanya bila terverifikasi |
| `POST admin/businesses/{id}/terminate` | superadmin | `{reason}` |
| `GET infaq/disbursements/{id}/proof` | publik | versi dengan data rekening ditutup |
| `GET admin/alerts`, `POST admin/alerts/{id}/ack` | semua admin | |
| `GET readyz` | publik | 200/503 `{db, migration_current, disk_ok}` |

## Isi request
| Endpoint | Body |
|---|---|
| `PATCH refunds/{id}/destination` | `{bank_name, account_number, account_holder}`; pembeli pemilik, hanya `menunggu_data` |
| `POST admin/refunds/{id}/reopen` | `{reason}`; transfer gagal, kembali ke `menunggu_data` |
| `POST admin/disputes/{id}/decide` | `{resolution: refund\|lanjut, fault?: seller\|platform, reason}`; `refund`: order `direfund` dan baris refund `menunggu_data` sebesar `total_amount`; `lanjut`: kembali ke status sebelumnya |
| `POST admin/orders/{id}/refund` | `{reason, fault}`; hanya `selesai` |
| `POST admin/payments/{id}/confirm-manual` | `{manual_ref, amount_received, proof_file_id}` |
| `POST admin/payouts` | `{business_id, amount, bank_fee}` |
| `POST admin/payouts/{id}/sent`, `/failed` | `{proof_file_id}` / `{reason}` |
| `POST admin/disbursements` | `{recipient, amount, bank_fee, proof_file_id, public_proof_file_id, note?}`; berkas publik adalah salinan dengan data rekening ditutup |
| `POST admin/ledger-adjustments` | `{account, business_id?, amount, reference, note}` |
| `POST admin/reconciliations` | `{buatqris_balance, bank_balance, in_transit, note?}`; server menghitung selisih |
| `POST me/products`, `PATCH me/products/{id}` | `{kind, name, category_id, description, price, price_is_from, origin, registration_no?, halal_cert_no?, available?, status?}`; `slug` dibuat server |
| `POST me/products/{id}/images` | `{file_id}` |
| `PUT me/products/{id}/images/order` | `{image_ids: []}` |
| `PATCH me/business` | `{name?, category_id?, description?, city?, service_area?, open_hours?, whatsapp?, logo_file_id?, nib?, halal_cert_no?, is_open?}` |
| `POST tickets` | `{kind, subject, message, file_id?}` |
| `POST tickets/{id}/messages`, `POST admin/tickets/{id}/messages` | `{body, file_id?}` |
| `PATCH admin/tickets/{id}`, `PATCH admin/reports/{id}` | `{status, note?}` |
| `POST orders/{id}/payment-proof` | `{file_id, note?}` |

## Filter dan urutan
| Daftar | Filter |
|---|---|
| `orders`, `me/sales`, `admin/orders` | `status, q, from, to` (admin juga `business, buyer`) |
| `admin/businesses`, `admin/users` | `status` atau `role`, `q`, `disabled` |
| `admin/payments`, `admin/payouts`, `admin/refunds`, `me/payouts` | `status, business, from, to` |
| `admin/ledger`, `me/ledger` | `account, business, from, to` |
| `admin/webhook-events` | `outcome, handled` |
| `admin/disputes`, `admin/reports`, `admin/tickets`, `tickets` | `status, kind, target_type, overdue` |
| `admin/audit-logs` | `actor_id, action, from, to` |

Urutan bawaan terbaru (`created_at DESC, id DESC`). `GET products`: `sort=terbaru|termurah|termahal`, `limit` 20 (maks 50), cursor berisi nilai urut dan id, `q` maks 100 karakter; cursor tidak sah 422.

## Pemeliharaan dan saklar
- `maintenance_mode`: katalog publik, `public/config`, `infaq`, `healthz`, `readyz`, webhook, jobs, login admin, dan `admin/*` tetap jalan; lainnya 503 `MAINTENANCE`. Jadwalkan di bawah 1 jam karena tenggat order tetap berjalan.
- `payments_enabled=false`: hanya `POST orders/{id}/payments` menjawab `PAYMENTS_DISABLED`.

## Kewajiban yang menahan hapus akun
Order belum `selesai`, `batal`, atau `direfund`; komplain terbuka; refund belum `terkirim`; pencairan `diproses`; saldo penjual bukan nol; usaha berstatus `menunggu_review`, `menunggu_ttd`, `aktif`, atau `ditangguhkan`. Anonimisasi mengganti data pribadi di `users`, mencabut sesi, dan mempertahankan catatan keuangan; identitas penjual yang pernah aktif dihapus 5 tahun setelah `berakhir`.

`download_url` selalu `PUBLIC_BASE_URL` + path `/api/v1`, diambil dengan `Bearer` (web lewat proxy SvelteKit).

## Matriks CRUD
| Data | Buat | Baca | Ubah | Hapus |
|---|---|---|---|---|
| Pengguna | daftar OTP; superadmin (admin) | sendiri; superadmin | sendiri; superadmin | anonimisasi; nonaktifkan |
| Sesi | masuk | sendiri | otomatis | sendiri; superadmin |
| Usaha | wizard | publik; mitra; verifikator | mitra; verifikator | draf dihapus; aktif ditutup |
| Identitas penjual | wizard | verifikator | mitra sebelum aktif; verifikator | retensi otomatis |
| Rekening | wizard | mitra; keuangan | mitra (OTP) | tidak, ada riwayat |
| Perjanjian | CLI; tanda tangan | mitra; superadmin | tidak (versi baru) | tidak |
| Kategori | verifikator | publik | verifikator | verifikator bila tidak dipakai |
| Produk dan foto | mitra | publik; mitra; verifikator | mitra; turunkan oleh verifikator | hapus lunak |
| Order | pembeli | pembeli, mitra, admin | lewat transisi status | tidak |
| Pembayaran | pembeli | pembeli; keuangan | sistem | tidak |
| Refund, pencairan, penyaluran | sistem; keuangan | terkait; keuangan | transisi status | tidak |
| Ledger, rekonsiliasi | sistem; keuangan | mitra (miliknya); keuangan | tidak | tidak |
| Komplain, tiket | pengguna | pihak terkait; verifikator | status oleh verifikator | tidak |
| Laporan | pengguna | verifikator | verifikator | tidak |
| Pengaturan | seed | superadmin; sebagian publik | superadmin | tidak |
| Audit log | sistem | superadmin | tidak | tidak |

## Lain
`GET /healthz` → `{status: "ok"}` (hanya tanda proses hidup). Foto publik di `/media/*`: produksi dilayani Caddy, lokal oleh FastAPI lewat proxy Vite.
