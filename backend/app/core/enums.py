from enum import StrEnum


class Role(StrEnum):
    USER = "user"
    VERIFIKATOR = "verifikator"
    KEUANGAN = "keuangan"
    SUPERADMIN = "superadmin"


ADMIN_ROLES = frozenset({Role.VERIFIKATOR, Role.KEUANGAN, Role.SUPERADMIN})


class SessionKind(StrEnum):
    USER = "user"
    TOTP_PENDING = "totp_pending"
    ADMIN = "admin"


class Client(StrEnum):
    WEB = "web"
    ANDROID = "android"


class OtpPurpose(StrEnum):
    LOGIN = "login"
    EMAIL_CHANGE_OLD = "email_change_old"
    EMAIL_CHANGE_NEW = "email_change_new"
    AGREEMENT_SIGN = "agreement_sign"
    BANK_CHANGE = "bank_change"


class ConsentDoc(StrEnum):
    TERMS = "terms"
    PRIVACY = "privacy"


class FileKind(StrEnum):
    KTP = "ktp"
    SELFIE = "selfie"
    LOGO = "logo"
    PRODUK = "produk"
    BUKTI = "bukti"
    LAMPIRAN = "lampiran"


PUBLIC_FILE_KINDS = frozenset({FileKind.LOGO, FileKind.PRODUK})


class BusinessStatus(StrEnum):
    DRAF = "draf"
    MENUNGGU_REVIEW = "menunggu_review"
    PERLU_PERBAIKAN = "perlu_perbaikan"
    DITOLAK = "ditolak"
    MENUNGGU_TTD = "menunggu_ttd"
    AKTIF = "aktif"
    DITANGGUHKAN = "ditangguhkan"
    BERAKHIR = "berakhir"


class Party(StrEnum):
    SELLER = "seller"
    FORBIS = "forbis"


class ProductKind(StrEnum):
    PRODUK = "produk"
    JASA = "jasa"


class ProductStatus(StrEnum):
    DRAF = "draf"
    AKTIF = "aktif"
    NONAKTIF = "nonaktif"


class DeliveryMethod(StrEnum):
    KURIR = "kurir"
    AMBIL = "ambil"
    JASA = "jasa"


class OrderStatus(StrEnum):
    DIAJUKAN = "diajukan"
    DITAWARKAN = "ditawarkan"
    MENUNGGU_BAYAR = "menunggu_bayar"
    DIBAYAR = "dibayar"
    DIKIRIM = "dikirim"
    SELESAI = "selesai"
    KOMPLAIN = "komplain"
    DIREFUND = "direfund"
    BATAL = "batal"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCESS = "success"
    EXPIRED = "expired"
    FAILED = "failed"


class FeeBy(StrEnum):
    BUYER = "buyer"
    USER = "user"


class ProofDecision(StrEnum):
    DITERIMA = "diterima"
    DITOLAK = "ditolak"


class Account(StrEnum):
    TITIPAN = "titipan"
    PENJUAL = "penjual"
    INFAQ = "infaq"
    PLATFORM = "platform"


class PayoutStatus(StrEnum):
    DIPROSES = "diproses"
    TERKIRIM = "terkirim"
    GAGAL = "gagal"


class RefundStatus(StrEnum):
    MENUNGGU_DATA = "menunggu_data"
    DIPROSES = "diproses"
    TERKIRIM = "terkirim"


class RefundFault(StrEnum):
    SELLER = "seller"
    PLATFORM = "platform"
    DUPLICATE = "duplicate"


class DisputeStatus(StrEnum):
    TERBUKA = "terbuka"
    SELESAI = "selesai"


class Resolution(StrEnum):
    REFUND = "refund"
    LANJUT = "lanjut"


class ReportTarget(StrEnum):
    PRODUCT = "product"
    BUSINESS = "business"
    USER = "user"


class ReportStatus(StrEnum):
    BARU = "baru"
    DITINDAK = "ditindak"
    DITOLAK = "ditolak"


class TicketKind(StrEnum):
    PENGADUAN = "pengaduan"
    KEBERATAN = "keberatan"
    DATA_PRIBADI = "data_pribadi"


class TicketStatus(StrEnum):
    BARU = "baru"
    DIPROSES = "diproses"
    MENUNGGU_PENGGUNA = "menunggu_pengguna"
    SELESAI = "selesai"
