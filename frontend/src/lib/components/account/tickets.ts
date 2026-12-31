import type { TicketKind, TicketStatus } from '#lib/api/index.js';
import { statusLabel } from '#lib/labels.js';

export const TICKET_KINDS: Record<TicketKind, { label: string; hint: string }> = {
	pengaduan: {
		label: 'Pengaduan',
		hint: 'Masalah belanja, pembayaran, atau akun. Dijawab dalam 2 hari kerja.'
	},
	keberatan: {
		label: 'Keberatan',
		hint: 'Tidak setuju dengan keputusan admin. Diputus dalam 14 hari kerja.'
	},
	data_pribadi: {
		label: 'Data pribadi',
		hint: 'Akses, perbaikan, atau penghapusan data. Diproses dalam 72 jam.'
	}
};

const STATUSES: TicketStatus[] = ['baru', 'diproses', 'menunggu_pengguna', 'selesai'];

export const TICKET_FILTERS = [
	{ value: undefined, label: 'Semua' },
	...STATUSES.map((value) => ({ value, label: statusLabel('ticket', value).label }))
];

export const parseStatus = (value: string | null): TicketStatus | undefined =>
	STATUSES.find((status) => status === value);
