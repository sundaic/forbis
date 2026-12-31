# Kasus dan Penanganannya

Semua berlaku di MVP kecuali ditandai. Tiap kasus yang menyentuh uang, status, atau hak akses wajib punya test; sebut ID-nya di nama test.

## Akun
| ID | Kasus | Penanganan |
|---|---|---|
| A1 | Daftar dengan email yang sudah terpakai | Diperlakukan sebagai masuk; jawaban layar sama; data lama tidak ditimpa |
| A2 | Kode kedaluwarsa, sudah dipakai, atau 10 kali salah gabungan | Minta kode baru (dibatasi) |
| A3 | Salah ketik email saat daftar | Tombol "ganti email" di layar kode; akun belum dibuat sebelum kode benar |
| A4 | Kode tidak sampai | Saran cek spam, kirim ulang setelah 60 detik, kontak admin |
| A5 | Tebak kode atau banjir permintaan kode | Batas per kode, per email, dan per IP |
| A10 | Email lama tidak bisa diakses lagi | Admin memverifikasi identitas lalu mengganti; tercatat; pencairan ditahan 72 jam |
| A11 | Nomor HP salah atau dipakai orang lain | Bisa diubah di profil; HP bukan kunci masuk |
| A12 | Permintaan akses, perbaikan, atau penarikan persetujuan data | Tiket `data_pribadi`, dipenuhi maks 3×24 jam |
| A6 | Hapus akun saat ada order aktif atau saldo | Ditolak sampai tuntas; setelah itu dianonimkan, catatan keuangan tetap |
| A7 | Akun dinonaktifkan saat ada order | Sesi dicabut; admin menyelesaikan ordernya |
| A8 | Admin kehilangan TOTP | Reset lewat CLI di server, tercatat di audit log |
| A9 | Sesi habis di tengah mengisi form | Masuk lagi lalu kembali ke halaman semula |

## Usaha
| ID | Kasus | Penanganan |
|---|---|---|
| U1 | Pendaftaran ditolak | Alasan ditampilkan; boleh daftar ulang |
| U9 | Foto KTP buram atau data tidak cocok | `perlu_perbaikan` dengan catatan per bagian; data lain tidak hilang |
| U10 | NIK sudah terdaftar di akun lain | Ditolak dengan pesan umum; admin diberi tahu |
| U11 | Wizard ditinggal di tengah | Draf tersimpan; email pengingat sekali |
| U12 | Menolak atau tidak menandatangani versi perjanjian baru | Setelah 30 hari tidak menerima order baru; saldo tetap dicairkan |
| U13 | Perjanjian terbit versi baru saat penjual sedang membaca | Tanda tangan ditolak bila versi berubah; tampilkan yang baru |
| U14 | Mitra minta hapus data | Data wajib simpan (perjanjian, transaksi) dipertahankan sampai masa retensi; sisanya dihapus |
| U15 | Belum punya NIB setelah 6 bulan | Pengingat 30 dan 7 hari sebelumnya; lewat batas tidak menerima order baru |
| U16 | Penjual keberatan atas biaya, sanksi, atau perubahan | Tiket `keberatan`; wajib dijawab maks 14 hari kerja, admin diperingatkan sebelum lewat |
| U2 | Nama usaha sama | Diperbolehkan; slug diberi akhiran |
| U3 | Klaim alumni palsu | Admin cek ke koordinator; tolak atau tangguhkan |
| U4 | Nama rekening beda dengan pemilik | Ditandai untuk diperiksa admin sebelum pencairan pertama |
| U5 | Rekening diganti (bisa karena akun dibajak) | OTP baru diminta, email ke pemilik, pencairan ditahan 72 jam |
| U6 | Penjual libur | Tutup sementara: produk terlihat, tombol order mati, order berjalan tetap diproses |
| U7 | Usaha ditangguhkan saat ada order | Belum dibayar: `batal`. Sudah dibayar: masuk `komplain`, admin memutuskan |
| U8 | Tutup usaha dengan order atau saldo tersisa | Selesaikan order dan pencairan dulu |

## Katalog
| ID | Kasus | Penanganan |
|---|---|---|
| K1 | Harga produk berubah setelah diajukan | Order menyimpan salinan; harga final dari penawaran |
| K2 | Produk dihapus/nonaktif padahal ada order | Hapus lunak; order tetap utuh, penjual bisa membatalkan yang belum dibayar |
| K3 | Barang habis | Penanda "habis": tidak bisa diorder |
| K4 | Barang/jasa terlarang atau tidak halal | Tombol laporkan; admin turunkan dengan alasan |
| K5 | Upload bukan gambar, terlalu besar, atau HEIC | Ditolak dengan pesan; input hanya menerima JPEG/PNG/WebP sehingga iPhone mengonversi |
| K6 | Script di deskripsi | Disimpan dan ditampilkan sebagai teks biasa |
| K7 | Pencarian kosong | Saran kategori dan produk terbaru |
| K8 | Tautan produk/usaha yang sudah tidak tayang | Halaman "tidak tersedia" (404) dengan tautan katalog |

## Order
| ID | Kasus | Penanganan |
|---|---|---|
| O1 | Klik "ajukan" dua kali / jaringan putus lalu kirim ulang | `client_key` unik per form; order yang sama dikembalikan |
| O2 | Memesan dari usaha sendiri | Ditolak |
| O3 | Penjual tidak merespons | Email pengingat; `batal` otomatis |
| O4 | Penjual merevisi harga saat pembeli menekan setuju | `offer_version` harus cocok; beda berarti 409, tampilkan harga baru |
| O5 | Revisi harga setelah disetujui | Tidak bisa; batalkan dan buat order baru |
| O6 | Total di atas batas QRIS atau di bawah Rp 1.000 | Penawaran ditolak dengan penjelasan (DP/termin di V2) |
| O7 | Batal dan setuju/lunas terjadi bersamaan | Update bersyarat; bila uang sudah masuk, dicatat dan wajib refund |
| O8 | Alamat salah | Bisa diubah selama `diajukan`; sesudahnya penjual merevisi penawaran atau order dibatalkan |
| O9 | Ambil sendiri atau jasa di tempat | Ongkir 0; label status disesuaikan ("siap diambil", "selesai dikerjakan") |
| O10 | Penjual tidak sanggup setelah dibayar | Ajukan komplain; admin refund |
| O11 | Ditandai dikirim padahal belum | Pembeli komplain; email pengingat sehari sebelum auto-selesai |
| O12 | Kurir lebih lama dari masa auto-selesai | Masa kurir 7 hari, plus perpanjang satu kali |
| O13 | Pembeli tidak pernah konfirmasi | Auto-selesai sesuai cara serah |
| O14 | Masalah baru diketahui setelah `selesai` | Pengaduan; admin bisa `direfund` dengan koreksi ledger, saldo negatif dipotong dari hak berikutnya |
| O15 | Membanjiri order palsu | Maks 10 order `diajukan` per pembeli; bisa dilaporkan |

## Pembayaran
| ID | Kasus | Penanganan |
|---|---|---|
| P1 | QR kedaluwarsa | Buat QR baru |
| P2 | Lunas setelah status kedaluwarsa | Tetap diterima |
| P3 | Bayar dua kali | Pembayaran kedua `needs_refund` |
| P4 | Nominal tidak persis (kode unik diabaikan) | Pembeli kirim bukti; admin cek status, lalu konfirmasi manual (`pembayaran.md`) |
| P5 | "Sudah bayar" tetapi masih `pending` | Tombol cek status (maks tiap 20 detik), lalu unggah bukti |
| P6 | Webhook hilang karena server mati/deploy | Job pengecekan |
| P7 | Webhook palsu, dobel, atau urutan terbalik | Tanda tangan, idempoten, status hanya maju |
| P8 | Webhook sandbox masuk produksi | Ditolak |
| P9 | Lunas untuk order yang sudah `batal` | Catat ke titipan, `needs_refund`, beri tahu admin |
| P10 | BuatQris mati atau lambat | Pesan coba lagi; order tidak dibatalkan otomatis selama pengecekan gagal |
| P11 | Akun BuatQris diblokir | Matikan pembayaran lewat saklar, katalog tetap jalan, rekonsiliasi, hubungi penyedia |
| P12 | Secret bocor | Regenerate token dan signing secret, cek penarikan dan transaksi |
| P13 | Timeout saat membuat QR | Baris `failed`; QR yatim tidak pernah ditampilkan |

## Komplain, refund, pencairan, infaq
| ID | Kasus | Penanganan |
|---|---|---|
| F1 | Komplain saat menunggu auto-selesai | Hitung mundur berhenti |
| F2 | Penjual tidak menanggapi komplain | Admin memutuskan setelah 3 hari (usulan) |
| F3 | Refund tetapi tujuan belum diketahui | Pembeli mengisi rekening/e-wallet; status `menunggu_data` |
| F4 | Transfer refund gagal | Tetap terbuka sampai berhasil; ledger ditulis saat terkirim |
| F5 | Saldo penjual lebih kecil dari biaya transfer | Dibawa ke periode berikut |
| F6 | Pencairan dobel | Maks satu pencairan `diproses` per usaha; saldo dipotong saat dibuat |
| F7 | Transfer pencairan gagal | Tandai `gagal`; entri pembalik mengembalikan saldo |
| F8 | Koreksi membuat saldo negatif | Dipotong dari hak berikutnya |
| F9 | Selisih rekonsiliasi | Pencairan ditahan sampai terjelaskan |
| F10 | Penjual membantah sudah menerima | Bukti transfer di riwayat pencairan |
| F11 | Tarif infaq diubah | Hanya order baru |
| F12 | Order dikoreksi setelah infaq tersalurkan | Entri koreksi; dikurangkan dari penyaluran berikut |
| F13 | Transaksi mencurigakan (beli ke akun sendiri, nominal tak wajar) | Tahan pencairan, periksa; hanya usaha terverifikasi yang bisa menerima |

## Sistem
| ID | Kasus | Penanganan |
|---|---|---|
| S1 | Server mati di tengah proses uang | Satu transaksi DB; semua tersimpan atau tidak sama sekali |
| S2 | `database is locked` | `busy_timeout`, transaksi pendek; bila sering, pindah PostgreSQL |
| S3 | Email gagal terkirim | Antrean dan coba ulang; status di aplikasi tetap acuan |
| S4 | Job berhenti | Peringatan; saat hidup lagi mengejar yang tertinggal |
| S5 | Pulih dari backup, data terbaru hilang | Matikan pembayaran, cocokkan dengan dasbor BuatQris dan mutasi bank, catat koreksi |
| S6 | Disk penuh | Peringatan di 80% |
| S7 | Mengakses data orang lain lewat ID | 404 |
| S8 | Permintaan hapus/salinan data pribadi | Diproses admin sesuai UU PDP |
| S9 | Aplikasi Android versi lama | Field baru diabaikan; di bawah `min_app_version` diminta memperbarui |
| S10 | Permintaan terkirim ulang karena sinyal putus | Hasil sama, tanpa order atau pembayaran ganda |
| S11 | Ponsel hilang | Cabut sesi perangkat dari daftar perangkat |
