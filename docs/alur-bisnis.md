# Alur Bisnis

Angka bertanda (usulan) menunggu `keputusan.md`.

## Peran
| Peran | Bisa apa |
|---|---|
| Pengunjung | Lihat katalog, cari, buka profil usaha, lihat laporan infaq |
| Pembeli | Ajukan order, bayar QRIS, konfirmasi terima, komplain |
| Penjual | Kelola usaha dan produk, proses order, lihat saldo dan pencairan |
| Admin | Verifikasi usaha, moderasi, tangani komplain/refund, cairkan dana, salurkan infaq |

Satu akun bisa menjadi pembeli sekaligus penjual. Penjual tidak bisa memesan dari usahanya sendiri.

## Pendaftaran
Pembeli: nama, email, HP, kode OTP. Penjual: verifikasi berlapis dan perjanjian mitra. Detail di `registrasi.md`. Hanya usaha `aktif` yang tayang; usaha `ditangguhkan` disembunyikan, order belum dibayar dibatalkan dan yang sudah dibayar masuk komplain.

UMKM umum nanti memakai alur yang sama tanpa data alumni.

## Waktu
Semua waktu bisnis mengikuti WIB (`Asia/Jakarta`).

## Order

```mermaid
stateDiagram-v2
    [*] --> diajukan
    diajukan --> ditawarkan
    ditawarkan --> menunggu_bayar
    menunggu_bayar --> dibayar
    dibayar --> dikirim
    dikirim --> selesai
    dibayar --> komplain
    dikirim --> komplain
    komplain --> selesai
    komplain --> direfund
    diajukan --> batal
    ditawarkan --> batal
    menunggu_bayar --> batal
```

| Dari → ke | Pelaku | Syarat |
|---|---|---|
| (baru) → `diajukan` | pembeli | usaha aktif, produk aktif, perjanjian penjual berlaku; alamat diisi bila produk barang |
| `diajukan` → `ditawarkan` | penjual | isi harga final dan ongkir; total Rp 1.000 sampai 5.000.000 |
| `ditawarkan` → `menunggu_bayar` | pembeli | setuju harga |
| `menunggu_bayar` → `dibayar` | sistem | pembayaran terverifikasi |
| `dibayar` → `dikirim` | penjual | barang dikirim, atau jasa selesai dikerjakan |
| `dikirim` → `selesai` | pembeli / sistem | otomatis setelah dikirim: kurir 7 hari, lainnya 3 hari; pembeli bisa memperpanjang sekali |
| `selesai` → `direfund` | admin | atas pengaduan, ledger dikoreksi |
| `dibayar`, `dikirim` → `komplain` | pembeli; penjual bila tidak bisa memenuhi | alasan wajib |
| `komplain` → `selesai` / `direfund` | admin | keputusan dan alasan dicatat |
| `komplain` → `dibayar` / `dikirim` | admin | komplain tidak diterima: kembali ke status sebelumnya |
| sebelum `dibayar` → `batal` | pembeli / penjual / sistem | lihat batas waktu |

Batas waktu (usulan), lewat batas menjadi `batal`:

| Status | Batas |
|---|---|
| `diajukan` | 3 hari |
| `ditawarkan` | 2 hari |
| `menunggu_bayar` | 1 hari |

- Satu order untuk satu penjual.
- Cara serah: kurir, ambil sendiri, atau jasa (digital di V2).
- Semua kasus khusus ada di `kasus.md`.
- `dibayar` lebih dari 7 hari belum `dikirim`: admin diberi tahu (usulan).
- QR kedaluwarsa: order tetap `menunggu_bayar`, pembeli membuat QR baru.
- Uang masuk untuk order yang sudah `batal` atau sudah lunas wajib direfund.

## Pembagian uang
| Contoh: barang 100.000, ongkir 10.000 | Rp |
|---|---|
| Total order | 110.000 |
| Biaya QRIS ke pembeli (testing), contoh 2% | 2.200 |
| Pembeli bayar, di luar kode unik | 112.200 |
| Infaq 5% dari harga barang/jasa, dibulatkan ke bawah | 5.000 |
| Hak penjual, sebelum biaya transfer | 105.000 |

Hak penjual = `credit_amount` − infaq. Dicatat saat `selesai`. Tabel di atas untuk testing; di produksi biaya QRIS ditanggung penjual (hak penjual 102.800). Detail di `pembayaran.md`.

## Pencairan dan infaq
- Seminggu sekali (usulan): admin tarik saldo BuatQris ke rekening platform, transfer manual ke penjual, unggah bukti.
- Infaq disalurkan berkala ke lembaga mitra. Halaman publik menampilkan terkumpul, tersalurkan, dan bukti.

## Notifikasi (email)
| Kejadian | Ke |
|---|---|
| Order baru, lunas, komplain | penjual |
| Penawaran, lunas, dikirim, refund | pembeli |
| Usaha disetujui/ditolak, pencairan | penjual |
| Usaha baru, komplain, perlu refund | admin |

Halaman order juga menyediakan tombol WhatsApp ke lawan transaksi.

## Risiko
- Platform memegang uang orang: rekening harus terpisah dari uang pribadi dan dicocokkan rutin.
- Akun BuatQris bisa diblokir dan saldonya tidak dikembalikan.
- Transaksi bisa dilakukan di luar platform.
- Platform gratis: biaya server, domain, email, dan admin perlu penanggung.

## Cakupan fitur
Daftar lengkap dan fasenya ada di `fitur.md`.
