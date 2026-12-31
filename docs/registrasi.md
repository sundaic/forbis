# Registrasi

## Pembeli: dibuat semudah mungkin
1. Isi **nama, email, nomor HP**. Satu layar.
2. Masukkan kode 6 digit dari email.
3. Selesai, langsung masuk.

- Tanpa password. Masuk berikutnya: email, lalu kode.
- Daftar dengan email yang sudah ada memperlakukannya sebagai masuk; nama dan HP lama tidak ditimpa, dan jawaban layar sama persis.
- Nomor HP dinormalkan ke `+62` dan belum diverifikasi; tidak dipakai untuk masuk.
- Alamat diminta saat order pertama, bukan saat daftar.
- Satu baris persetujuan syarat dan privasi di bawah tombol.

## Penjual: diperiksa ketat
Berawal dari akun biasa, lalu "Daftar jadi mitra". Draf tersimpan tiap langkah.

| Langkah | Data |
|---|---|
| 0. Pengantar | Syarat, dokumen yang disiapkan, pratinjau perjanjian dan infaq 5% |
| 1. Data diri | Nama sesuai KTP, NIK, tempat/tanggal lahir, alamat, foto KTP, swafoto dengan KTP |
| 2. Data alumni | Pesantren, angkatan, nama dan HP satu referensi (koordinator/alumni) |
| 3. Data usaha | Nama, kategori, deskripsi, kota, logo/foto usaha (opsional); NIB (atau "belum punya": label "Dalam Proses Legalisasi", batas 6 bulan, tautan OSS); sertifikat halal bila ada. Izin edar diisi per produk; kompetensi ditulis di deskripsi |
| 4. Rekening | Bank, nomor, nama pemilik (harus sama dengan KTP) |
| 5. Pernyataan | Produk halal dan legal, data benar, setuju pemrosesan data pribadi |

```mermaid
stateDiagram-v2
    [*] --> draf
    draf --> menunggu_review: kirim
    menunggu_review --> perlu_perbaikan: admin minta revisi
    perlu_perbaikan --> menunggu_review: kirim ulang
    menunggu_review --> ditolak
    menunggu_review --> menunggu_ttd: admin setuju
    menunggu_ttd --> aktif: kedua pihak tanda tangan
    aktif --> ditangguhkan
    ditangguhkan --> aktif
    aktif --> berakhir
```

- Review admin: cocokkan KTP, swafoto, rekening; hubungi referensi; wawancara singkat via telepon/WA bila ragu. Target jawaban 3 hari kerja (usulan).
- Hanya usaha `aktif` yang tayang dan menerima order.
- `ditolak` wajib disertai alasan; boleh daftar ulang.

## Tanda tangan perjanjian
1. Penjual membaca perjanjian versi terbaru (`legal/perjanjian-kemitraan.md`) sampai bawah.
2. Centang poin kunci satu per satu: infaq 5%, pencairan, barang terlarang, sanksi.
3. Ketik nama lengkap, masukkan kode OTP baru.
4. Admin yang berwenang menandatangani dari sisi Forbis dengan cara yang sama.
5. PDF final dikirim ke penjual dan bisa diunduh.

Yang disimpan: versi, hash SHA-256 dokumen, waktu (WIB), IP, user agent, ID OTP.

Versi baru perjanjian: diberitahukan 30 hari sebelum berlaku; tanpa persetujuan, usaha tidak menerima order baru. Order berjalan memakai versi lama. Penjual bisa mengajukan keberatan (dijawab maks 14 hari kerja).

Teks perjanjian: `legal/perjanjian-kemitraan.md`. Penjual minimal 18 tahun atau sudah menikah.

Ini tanda tangan elektronik **tidak tersertifikasi**; kekuatan buktinya lebih lemah daripada lewat PSrE (V2). e-Meterai: di MVP admin membubuhkannya pada PDF final lalu mengunggah ulang.

## Data sensitif penjual
NIK dienkripsi; foto KTP dan swafoto disimpan terenkripsi di luar folder publik; hanya admin verifikator yang bisa membuka, dan setiap pembukaan dicatat.
