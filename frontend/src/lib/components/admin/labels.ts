import type { ReportTarget, Role, TicketKind } from '#lib/api/index.js';

export const ROLE_LABELS: Record<Role, string> = {
	user: 'Pengguna',
	verifikator: 'Verifikator',
	keuangan: 'Keuangan',
	superadmin: 'Superadmin'
};

export const TICKET_KIND_LABELS: Record<TicketKind, string> = {
	pengaduan: 'Pengaduan',
	keberatan: 'Keberatan',
	data_pribadi: 'Data pribadi'
};

export const REPORT_TARGET_LABELS: Record<ReportTarget, string> = {
	product: 'Produk',
	business: 'Usaha',
	user: 'Pengguna'
};

export const toOptions = (labels: Record<string, string>) =>
	Object.entries(labels).map(([value, label]) => ({ value, label }));
