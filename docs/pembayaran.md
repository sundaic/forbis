# Pembayaran dan Pembukuan

## BuatQris
`POST https://api.buatqris.site`, form-urlencoded, dibedakan `action`. Env di `scaffold.md`.

| Dipakai | Keterangan |
|---|---|
| `api_create_qris` | `amount` = total order (barang + ongkir), `fee_by`, `callback_url`. Maks 60/menit |
| `api_check_status` | Maks 1 kali per 20 detik per transaksi |
| Webhook | `payment.success`, `payment.expired`, `payment.failed` |
| `api_withdraw` | Tidak dipakai; tarik lewat dasbor supaya PIN tidak disimpan |

Panggilan keluar: timeout 10 detik, `create` tidak diulang otomatis. Periksa `success`, bukan hanya kode HTTP.

## Angka
| Kolom | Arti |
|---|---|
| `amount` | total order yang kita kirim |
| `total_amount` | yang dibayar pembeli, dari respons (termasuk kode unik dari BuatQris) |
| `amount_uniq` | kode unik; tidak masuk saldo kita |
| `admin_fee` | biaya QRIS |
| `credit_amount` | yang masuk saldo BuatQris |

Di produksi `fee_by=user`: biaya QRIS mengurangi `credit_amount` sehingga **ditanggung penjual**, dan tertulis di perjanjian serta layar penawaran. `buyer` hanya testing.

Contoh produksi, barang 100.000 + ongkir 10.000, biaya 2%: pembeli bayar 110.000 (+ kode unik), `credit` 107.800, infaq 5.000, hak penjual 102.800.

Arti persis `credit_amount` dan `amount` pada kedua mode wajib dipastikan dengan respons dan webhook sandbox asli di Fase 4, lalu dijadikan fixture test.

## Membuat QR
1. Order `menunggu_bayar`, milik pembeli, pembayaran aktif.
2. Dalam satu transaksi: tandai `pending` yang lewat `expired_at` menjadi `expired`; bila masih ada `pending`, kembalikan itu (tanpa `qr_url`: "sedang dibuat"); bila tidak, sisipkan baris baru dengan `expired_at` sementara +60 detik.
3. Panggil API, simpan respons. Gagal: `failed`, balas 502.

## Webhook dan cek status
Keduanya lewat satu fungsi.
1. Verifikasi `X-BuatQris-Signature` (`sha256=` HMAC body mentah, `hmac.compare_digest`). Salah: 401.
2. Catat `webhook_events`.
3. `is_test` tidak sama dengan `BUATQRIS_TEST`, transaksi tidak dikenal, atau `amount` beda: balas 200, peringatkan admin, tidak mengubah apa pun.
4. Status sesuai `database.md`; `success` final.
5. Satu transaksi: ubah pembayaran, ledger, order (`paid_payment_id`), antrean email.
6. Setiap `success` menulis `titipan +credit`, termasuk ganda dan order `batal`; yang tidak bisa dipakai order ditandai `needs_refund` dan dibuatkan baris `refunds`.
7. Balas 2xx dalam 6 detik.

Pengirim hanya mencoba ulang sekali, jadi job mengecek pembayaran tertinggal.

## Konfirmasi manual
Untuk pembayaran yang tidak terdeteksi (P4). Admin (TOTP) menjalankan cek status dulu. Bila tetap tidak, `confirm-manual` dengan nomor referensi dasbor BuatQris (unik), nominal diterima, dan bukti; lewat fungsi yang sama (`source=manual`), tercatat di audit log. Nominal tidak cocok: `titipan +credit`, `needs_refund`, order tetap belum lunas.

## Ledger
Saldo = jumlah `ledger_entries`. Akun: `titipan`, `penjual`, `infaq`, `platform`.

| Kejadian (`event_key`) | titipan | penjual | infaq | platform |
|---|---|---|---|---|
| `paid:{payment}` | +credit | | | |
| `complete:{order}` | −credit | +(credit − infaq) | +infaq | |
| `uncomplete:{order}` (refund setelah selesai) | +credit | −(credit − infaq) | −infaq | |
| `refund:{refund}`, salah penjual, nominal R, biaya B | −credit | −(R + B − credit) | | |
| `refund:{refund}`, platform atau ganda | −credit | | | −(R + B − credit) |
| `payout:{id}` T, biaya B | | −(T + B) | | |
| `payout_reversal:{id}` | | +(T + B) | | |
| `disb:{id}` I, biaya B | | | −I | −B |
| `adj:{referensi}` | | sesuai koreksi | | |

`adj` dipakai untuk modal awal atau top-up, biaya bank, bunga, biaya tarik BuatQris, dan koreksi; wajib alasan dan referensi unik. `credit` pada `complete` adalah milik `paid_payment_id`. Saldo penjual atau infaq negatif dipotong dari hak berikutnya.

## Rekonsiliasi
`saldo BuatQris + saldo rekening + tarik dalam perjalanan = jumlah ledger + pencairan diproses (T + B)`

Tiap hasil disimpan. Membuat pencairan butuh rekonsiliasi selisih nol dalam 24 jam terakhir.

## Refund
MVP hanya penuh: `amount = total_amount` pembayaran itu. Satu refund per pembayaran. Pembeli mengisi rekening, admin transfer manual, unggah bukti; ledger ditulis saat `diproses → terkirim`. Maks 7 hari kerja setelah disetujui dan rekening lengkap.

## Pencairan
Dalam satu `BEGIN IMMEDIATE`: tidak ada penahanan otomatis atau manual, tidak ada komplain terbuka pada order usaha itu, `T + B <= saldo`, lalu tulis payout dan ledger. `diproses → terkirim/gagal` dengan update bersyarat; pembalik ditulis sekali. Rekening disalin ke baris payout.

Penahanan otomatis (`payout_hold_until`, 72 jam setelah ganti rekening atau email, tidak bisa dilepas admin) terpisah dari penahanan manual (`manual_hold_at`, lewat `hold`/`release-hold`).

Perkiraan biaya QRIS dan transfer (`qris_fee_estimate_bps`, `payout_bank_fee_estimate`) ditampilkan di layar penawaran dan saldo; angka final dari respons BuatQris dan bank.
