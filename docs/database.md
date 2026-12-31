# Database dan State

## Konvensi kolom
- `id INTEGER PRIMARY KEY`; `created_at` dan `updated_at` wajib (baris append-only tanpa `updated_at`).
- Waktu memakai `UTCDateTime` (TypeDecorator): menolak nilai tanpa zona, menyimpan UTC, mengembalikan nilai ber-zona.
- Uang `INTEGER NOT NULL CHECK (>= 0)`, kecuali `ledger_entries.amount` yang bertanda.
- Enum `TEXT NOT NULL CHECK (... IN ...)`. Boolean `INTEGER NOT NULL DEFAULT 0`.
- Email di-trim dan huruf kecil; HP format `+62...`.
- FK `ON DELETE RESTRICT`. Kolom bertanda `?` boleh kosong.

## Akun
| Tabel | Kolom | Batasan |
|---|---|---|
| users | name, email, phone?, role (user/verifikator/keuangan/superadmin), totp_secret?(terenkripsi), totp_last_step?, address?, city?, postal_code?, email_verified_at?, disabled_at? | email unik |
| sessions | token_hash, user_id, kind (user/totp_pending/admin), client (web/android), device_name?, expires_at, absolute_expires_at, last_seen_at, ip, user_agent | token_hash unik |
| email_otps | email, user_id?, purpose, code_hmac, payload_name?, payload_phone?, expires_at, attempts, used_at? | index (email, purpose) |
| user_consents | user_id, document (terms/privacy), version, ip | |

`purpose`: `login`, `email_change_old`, `email_change_new`, `agreement_sign`, `bank_change`.

## Mitra
| Tabel | Kolom | Batasan |
|---|---|---|
| businesses | owner_id, category_id?, name?, slug?, description?, city?, service_area?, open_hours?, logo?, whatsapp?, pesantren?, batch_year?, bank_name?, bank_account?, bank_holder?, nib?, nib_verified_at?, nib_deadline_at?, halal_cert_no?, is_open, status, review_notes?(JSON per langkah), submitted_at?, approved_at?, alumni_verified_at?, halal_verified_at?, payout_hold_until?, manual_hold_at?, manual_hold_reason?, termination_requested_at?, ended_at?, wizard_reminded_at? | owner_id unik, slug unik |
| seller_identities | business_id, nik_encrypted, nik_hmac, legal_name, birth_place, birth_date, address, ktp_file, selfie_file, reference_name, reference_phone | business_id unik, nik_hmac unik |
| business_bank_history | business_id, changed_by, old_*, new_*, otp_id | append-only |
| agreement_versions | version, file, sha256, published_at, deadline_at? | version unik |
| agreement_signatures | version_id, business_id, party (seller/forbis), signer_id, signed_name, checklist(JSON)?, otp_id, ip, user_agent | unik (version_id, business_id, party) |
| agreement_documents | version_id, business_id, file, sha256, stamped_at?, stamped_by? | unik (version_id, business_id) |

Kolom bisnis boleh kosong selama `draf`; kelengkapan diperiksa saat `submit`.

## Katalog dan order
| Tabel | Kolom | Batasan |
|---|---|---|
| categories | name, slug | slug unik |
| products | business_id, category_id, kind (produk/jasa), name, slug, description, price, price_is_from, origin, registration_no?, halal_cert_no?, halal_verified_at?, status, available, taken_down_at?, taken_down_reason?, deleted_at? | index (status, category_id, created_at, id), (status, price, id), (business_id) |
| product_images | product_id, file, position | maks 5 |
| orders | buyer_id, business_id, client_key, status, delivery_method (kurir/ambil/jasa), offer_version, subtotal, shipping_cost, infaq_rate_bps, infaq_amount, recipient_name, recipient_phone, address?, note?, tracking_note?, deadline_at?, extended_at?, paid_payment_id? | unik (buyer_id, client_key); index (status, deadline_at) |
| order_items | order_id, product_id, name, price, qty | qty > 0 |
| order_events | order_id, from_status?, to_status, actor_id?, reason? | append-only |

## Uang
| Tabel | Kolom | Batasan |
|---|---|---|
| payments | order_id, transaction_id?, amount, total_amount?, amount_uniq?, admin_fee?, credit_amount?, fee_by, qr_url?, status, source? (webhook/check/manual), manual_ref?, expired_at, paid_at?, last_checked_at?, needs_refund | transaction_id unik; manual_ref unik; satu `pending` per order |
| webhook_events | body_sha256, transaction_id?, amount?, is_test?, outcome, payment_id?, handled_by?, handled_at? | hanya tanda tangan valid |
| payment_proofs | payment_id, file, note, reviewed_by?, decision? (diterima/ditolak) | file privat |
| ledger_entries | account, business_id?, order_id?, event_key, amount, note | unik (event_key, account); append-only |
| payouts | business_id, amount, bank_fee, bank snapshot, status, proof_file?, admin_id | satu `diproses` per usaha |
| refunds | order_id, payment_id, amount, bank_fee, fault (seller/platform/duplicate), destination?(JSON bank, nomor, nama), status, proof_file?, admin_id? | payment_id unik |
| disbursements | recipient, amount, bank_fee, proof_file, public_proof_file, note?, admin_id | |
| reconciliations | admin_id, buatqris_balance, bank_balance, in_transit, expected, difference, note | append-only |

## Dukungan dan sistem
| Tabel | Kolom |
|---|---|
| disputes | order_id, opened_by, reason, status, resolution?, resolved_by?, resolved_at? (satu `terbuka` per order) |
| dispute_messages | dispute_id, author_id, body, file? |
| reports | reporter_id, target_type (product/business/user), target_id, reason, status, note? |
| tickets | user_id, kind (pengaduan/keberatan/data_pribadi), subject, status, first_response_due_at, resolution_due_at, first_responded_at? |
| ticket_messages | ticket_id, author_id, body, file? |
| files | owner_id, kind, path, mime, size, sha256, encrypted |
| settings | key (PK), value (JSON), updated_by? |
| rate_limits | key, window_start, count (PK: key, window_start) |
| job_state | name (PK), locked_until?, last_tick_at?, last_error? |
| admin_alerts | key, severity, message, acknowledged_at? (satu terbuka per key) |
| email_outbox | to, template, subject, body, sent_at?, attempts, last_error? |
| audit_logs | actor_id?, action, target, detail(JSON), ip? (append-only) |

OTP tidak pernah masuk `email_outbox`. Semua kolom `*_file`, `file`, dan `logo` merujuk ke `files.id`; berkas yang tidak dipakai 24 jam dihapus oleh job.

## Status
| Entitas | Nilai |
|---|---|
| business | `draf`, `menunggu_review`, `perlu_perbaikan`, `ditolak`, `menunggu_ttd`, `aktif`, `ditangguhkan`, `berakhir` |
| product | `draf`, `aktif`, `nonaktif` |
| order | `diajukan`, `ditawarkan`, `menunggu_bayar`, `dibayar`, `dikirim`, `selesai`, `komplain`, `direfund`, `batal` |
| payment | `pending`, `success`, `expired`, `failed` |
| payout | `diproses`, `terkirim`, `gagal` |
| refund | `menunggu_data`, `diproses`, `terkirim` |
| dispute | `terbuka`, `selesai` (resolution: `refund`, `lanjut`) |
| report | `baru`, `ditindak`, `ditolak` |
| ticket | `baru`, `diproses`, `menunggu_pengguna`, `selesai` |

## Transisi yang perlu ditegaskan
- Semua transisi: `UPDATE ... WHERE id=? AND status=?` (penawaran juga `AND offer_version=?`); 0 baris berarti 409.
- `ditawarkan → ditawarkan`: penjual merevisi, `offer_version` naik, batas waktu diulang. Tidak ada revisi setelah `menunggu_bayar`.
- `selesai → direfund`: hanya admin, atas pengaduan; ledger dibalik lebih dulu (`pembayaran.md`).
- `payment`: `pending → success/expired/failed`; `expired/failed → success` diterima; `success` final.
- Perpanjangan: pembeli, sekali, hanya `dikirim` tanpa komplain terbuka; menambah 7 hari (kurir) atau 3 hari.
- Business: `ditolak → draf` (baris yang sama, daftar ulang). `aktif/ditangguhkan → berakhir` bila tidak ada order terbuka, komplain, dan saldo nol.
- Menangguhkan usaha dalam satu transaksi: order belum dibayar menjadi `batal`, yang sudah dibayar menjadi `komplain`.
- NIB lewat batas bukan status baru: `aktif` tanpa NIB dengan `nib_deadline_at` terlewat tidak menerima order.
- `nib_deadline_at` = submit pertama + 6 bulan kalender, pukul 23:59:59 WIB.

- Keputusan komplain `lanjut`: order kembali ke status sebelum komplain (`dibayar` atau `dikirim`, dari `order_events`); untuk `dikirim` batas waktu dihitung ulang penuh.
- Admin `complete` hanya dari `dikirim`; admin `cancel` hanya sebelum `dibayar`.
- Order baru ditolak bila penjual belum menandatangani versi perjanjian berlaku yang `deadline_at`-nya sudah lewat.
- Produk dengan `taken_down_at` tidak tampil dan tidak bisa diorder apa pun `status`-nya; hanya `restore` admin yang mengosongkannya.
- Mengubah nomor halal atau NIB mengosongkan tanda verifikasinya.
- Terminasi oleh Forbis: usaha ditangguhkan dan `termination_requested_at` diisi; menjadi `berakhir` setelah order, komplain, dan saldo tuntas.

## PRAGMA
Dipasang lewat satu event `connect` yang dipakai api, jobs, dan Alembic (migrasi mematikan `foreign_keys` lalu memeriksanya sebelum commit). Setelah `busy_timeout` habis: 503 `SERVICE_BUSY`.

`journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`, `synchronous=FULL`. Transaksi tulis `BEGIN IMMEDIATE`; tidak ada transaksi terbuka saat memanggil layanan luar. Alembic `render_as_batch=True`, migrasi maju saja.
