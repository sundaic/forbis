export type Tone = 'neutral' | 'info' | 'warning' | 'success' | 'danger';

type Labels = Record<string, readonly [label: string, tone: Tone]>;

// Enum values come from backend/app/core/enums.py.
const LABELS = {
	order: {
		diajukan: ['Menunggu penjual', 'warning'],
		ditawarkan: ['Penawaran masuk', 'info'],
		menunggu_bayar: ['Menunggu pembayaran', 'warning'],
		dibayar: ['Dibayar', 'info'],
		dikirim: ['Dikirim', 'info'],
		selesai: ['Selesai', 'success'],
		komplain: ['Dikomplain', 'danger'],
		direfund: ['Direfund', 'neutral'],
		batal: ['Batal', 'neutral']
	},
	payment: {
		pending: ['Menunggu', 'warning'],
		success: ['Lunas', 'success'],
		expired: ['Kedaluwarsa', 'neutral'],
		failed: ['Gagal', 'danger']
	},
	business: {
		draf: ['Draf', 'neutral'],
		menunggu_review: ['Menunggu review', 'warning'],
		perlu_perbaikan: ['Perlu perbaikan', 'warning'],
		ditolak: ['Ditolak', 'danger'],
		menunggu_ttd: ['Menunggu tanda tangan', 'info'],
		aktif: ['Aktif', 'success'],
		ditangguhkan: ['Ditangguhkan', 'danger'],
		berakhir: ['Berakhir', 'neutral']
	},
	product: {
		draf: ['Draf', 'neutral'],
		aktif: ['Aktif', 'success'],
		nonaktif: ['Nonaktif', 'neutral']
	},
	payout: {
		diproses: ['Diproses', 'warning'],
		terkirim: ['Terkirim', 'success'],
		gagal: ['Gagal', 'danger']
	},
	refund: {
		menunggu_data: ['Menunggu data rekening', 'warning'],
		diproses: ['Diproses', 'info'],
		terkirim: ['Terkirim', 'success']
	},
	dispute: {
		terbuka: ['Terbuka', 'warning'],
		selesai: ['Selesai', 'success']
	},
	report: {
		baru: ['Baru', 'warning'],
		ditindak: ['Ditindak', 'success'],
		ditolak: ['Ditolak', 'neutral']
	},
	ticket: {
		baru: ['Baru', 'warning'],
		diproses: ['Diproses', 'info'],
		menunggu_pengguna: ['Menunggu balasanmu', 'warning'],
		selesai: ['Selesai', 'success']
	}
} satisfies Record<string, Labels>;

export type StatusKind = keyof typeof LABELS;

/** Unknown values are shown as "Lainnya": the API may add statuses (docs/api.md). */
export function statusLabel(kind: StatusKind, value: string): { label: string; tone: Tone } {
	const [label, tone] = (LABELS[kind] as Labels)[value] ?? ['Lainnya', 'neutral'];
	return { label, tone };
}

export const DELIVERY_LABELS: Record<string, string> = {
	kurir: 'Diantar kurir',
	ambil: 'Ambil di tempat',
	jasa: 'Layanan jasa'
};
