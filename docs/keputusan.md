# Keputusan

## Sudah diputuskan
- Pembayaran masuk ke platform dulu, lewat QRIS BuatQris.
- Biaya QRIS ditanggung pembeli, khusus masa testing.
- FastAPI, SvelteKit + shadcn-svelte, SQLite.
- Pembeli daftar cukup nama, email, HP. Penjual diperiksa ketat dan menandatangani perjanjian dengan Forbis.
- Arah produk syariah, zona waktu WIB, keamanan mengacu OWASP Top 10.
- Forbis akan berbadan hukum; dokumen legal disiapkan dari sekarang (`legal/`).
- Masa simpan data: keuangan 10 tahun, lainnya 5 tahun (PP 80/2019).

## Terbuka
Selama belum diputuskan, dokumen lain memakai kolom usulan.

| # | Pertanyaan | Usulan |
|---|---|---|
| 1 | 5% itu wakaf atau infaq/sedekah? | Sebut "infaq" sampai ada nazhir mitra dan akad yang jelas |
| 2 | Lembaga penerima? | Lembaga amal/nazhir resmi |
| 3 | Penanggung 5%? | Penjual |
| 4 | Biaya transfer bank dan biaya tarik BuatQris? | Transfer: penjual. Tarik: platform |
| 5 | Jadwal pencairan? | Seminggu sekali |
| 6 | Batas waktu order dan auto-selesai? | 3 / 2 / 1 hari; auto-selesai kurir 7 hari, lainnya 3 hari |
| 7 | Batas waktu refund dan pengaduan? | Refund 7 hari kerja; pengaduan dijawab 2 hari, selesai 14 hari kerja |
| 8 | Verifikasi alumni? | Admin, dibantu koordinator angkatan |
| 9 | Pembeli wajib punya akun? | Ya untuk order, tidak untuk melihat katalog |
| 10 | Kategori awal? | Makanan, fashion, jasa, pendidikan, lainnya |
| 11 | Layanan email? | SMTP transaksional dengan domain sendiri |
| 12 | Domain dan server? | Satu VPS 2 vCPU / 4 GB sudah cukup |
| 13 | Nama tampil, logo, warna? | Belum ada usulan |
| 14 | Penanggung biaya operasional? | Belum ada usulan |
| 15 | Admin memutus komplain tanpa tanggapan setelah berapa lama? | 3 hari |
| 16 | Cara masuk? | Kode OTP ke email, tanpa password |
| 17 | Bentuk badan hukum? | PT atau koperasi (yayasan tidak boleh berusaha langsung) |
| 18 | Perlu KTP dan swafoto penjual? | Ya, terenkripsi |
| 19 | Dokumen identitas pendaftar yang tidak jadi aktif dihapus kapan? | 90 hari |
| 20 | Siapa dewan syariah/ustadz pendamping? | Belum ada usulan |
| 21 | Rokok dan vape boleh dijual? | Tidak |
| 22 | Biaya QRIS di produksi ditanggung siapa? | Penjual (sudah ditulis di draf perjanjian) |
| 23 | Penahanan pencairan setelah ganti rekening atau email? | 72 jam |

## Wajib dicek sebelum pakai uang sungguhan (belum diverifikasi)
- Ganti `BUATQRIS_FEE_BY` ke `user`: surcharge QRIS ke pembeli dilarang (PBI 23/6/PBI/2021 Pasal 52).
- Konfirmasi tertulis dari BuatQris: boleh dipakai marketplace yang menampung uang banyak penjual, dan lewat PJP berizin mana QRIS diterbitkan.
- Menampung lalu meneruskan uang pihak lain bisa memerlukan izin Bank Indonesia. Alternatif: split payment dari gateway berizin.
- Wakaf uang harus dijaga pokoknya dan dikelola nazhir terdaftar (UU 41/2004).
- Penghimpunan dana dari publik bisa memerlukan izin.
- Akad fee 5% ditanyakan ke ustadz/dewan syariah pesantren.
- Kewajiban pendaftaran PSE dan kepatuhan UU PDP.
