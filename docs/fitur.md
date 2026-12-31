# Semua Fitur

`MVP` = rilis pertama. `V2` = setelah MVP dipakai penjual nyata. `V3` = bila ada kebutuhan terbukti.

## Akun
| Fitur | Fase |
|---|---|
| Daftar pembeli: nama, email, HP, kode OTP | MVP |
| Masuk tanpa password, kirim ulang kode, keluar | MVP |
| Login OTP via WhatsApp | V2 |
| Ubah profil dan email (email baru diverifikasi ulang) | MVP |
| Keluar dari semua perangkat | MVP |
| Hapus akun (anonimisasi) | MVP |
| Buat admin pertama dan reset TOTP lewat CLI server | MVP |
| Banyak alamat tersimpan | V2 |
| Masuk dengan Google | V3 |

## Usaha
| Fitur | Fase |
|---|---|
| Wizard mitra: identitas, alumni, usaha, rekening; simpan draf | MVP |
| Review admin, minta perbaikan, tolak, setujui | MVP |
| Perjanjian mitra: baca, tanda tangan dua pihak, PDF, versi baru | MVP |
| Label sertifikat halal | MVP |
| NIB atau label "Dalam Proses Legalisasi" dengan batas waktu | MVP |
| Menu Bantuan: pengaduan, keberatan, permintaan data pribadi | MVP |
| Tanda tangan tersertifikasi (PSrE) | V2 |
| Profil: logo, deskripsi, kota, area layanan, jam buka, WhatsApp | MVP |
| Tutup sementara (libur) | MVP |
| Rekening pencairan, riwayat perubahan | MVP |
| Tutup usaha permanen | MVP |
| Pendaftaran UMKM umum (tanpa data alumni) | V2 |
| Beberapa staf per usaha, pindah kepemilikan | V3 |

## Katalog
| Fitur | Fase |
|---|---|
| Kategori dikelola admin | MVP |
| Produk/jasa: draf, aktif, nonaktif, foto, "tersedia/habis" | MVP |
| Harga tetap atau "mulai dari" | MVP |
| Cari; filter kategori, kota, jenis, harga; urutkan | MVP |
| Bagikan ke WhatsApp, pratinjau tautan | MVP |
| Ubah tersedia/habis dari daftar, duplikat produk | MVP |
| Saran pencarian | V2 |
| Laporkan produk/usaha | MVP |
| Varian, stok berjumlah | V2 |
| Favorit, produk unggulan, banner | V2 |
| Ulasan dan rating (hanya order selesai) | V2 |

## Order
| Fitur | Fase |
|---|---|
| Ajukan, tawar harga final, setuju, batal | MVP |
| Cara serah: kurir, ambil sendiri, jasa | MVP |
| Cara serah digital (unduhan setelah lunas) | V2 |
| Catatan resi/bukti pengiriman | MVP |
| Perpanjang masa konfirmasi satu kali | MVP |
| Riwayat status, bukti bayar yang bisa dicetak | MVP |
| Pesan lagi | V2 |
| Jadwal booking jasa, DP dan termin (juga untuk total di atas batas QRIS) | V2 |
| Keranjang multi-penjual | V3 |

## Pembayaran dan keuangan
| Fitur | Fase |
|---|---|
| QRIS, buat ulang QR, cek status, bukti manual bila tidak terdeteksi | MVP |
| Ledger, saldo penjual, riwayat pencairan | MVP |
| Pencairan manual, refund penuh, koreksi oleh admin | MVP |
| Rekonsiliasi, ekspor CSV | MVP |
| Halaman infaq publik dan penyaluran | MVP |
| Refund sebagian | V2 |
| Gateway berizin dengan split payment / pencairan otomatis | V2 |
| Infaq tambahan sukarela | V3 |

## Komplain dan moderasi
| Fitur | Fase |
|---|---|
| Komplain dengan foto bukti, utas pesan pembeli-penjual-admin | MVP |
| Turunkan produk, tangguhkan usaha/akun, alasan tercatat | MVP |
| Audit log | MVP |

## Admin
| Fitur | Fase |
|---|---|
| Dasbor antrean: verifikasi, komplain, refund, pencairan, laporan | MVP |
| Kelola pengguna, usaha, kategori | MVP |
| Saklar: matikan pembayaran, mode pemeliharaan | MVP |
| Ubah batas waktu order dan perkiraan biaya | MVP |
| Role admin: superadmin, verifikator, keuangan; kelola admin | MVP |
| Persetujuan dua orang untuk pencairan | V2 |
| Statistik penjualan, pengumuman | V2 |

## Notifikasi dan kanal
| Fitur | Fase |
|---|---|
| Email, tombol chat WhatsApp | MVP |
| Pasang di layar utama (manifest dan ikon) | MVP |
| Pusat notifikasi di aplikasi, mode offline | V2 |
| Notifikasi WhatsApp otomatis | V2 |
| Aplikasi Android (Flutter) untuk pembeli dan penjual | V2 |
| Notifikasi push (token perangkat) | V2 |
| Chat internal | V3 |
