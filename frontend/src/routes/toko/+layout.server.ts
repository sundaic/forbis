import { redirect } from '@sveltejs/kit';
import { mitraGetApplication } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import type { LayoutServerLoad } from './$types';

// Sections each business status may open; the API enforces the same rules on every write.
const ALLOWED: Record<string, readonly string[]> = {
	aktif: ['', 'produk', 'pesanan', 'saldo', 'perjanjian', 'pengaturan'],
	ditangguhkan: ['', 'produk', 'pesanan', 'saldo', 'perjanjian', 'pengaturan'],
	berakhir: ['', 'pesanan', 'perjanjian'],
	menunggu_ttd: ['perjanjian']
};

export const load: LayoutServerLoad = async (event) => {
	const { locals, url } = event;
	const status = locals.user?.business?.status ?? null;
	const section = url.pathname.split('/')[2] ?? '';
	const allowed = (status && ALLOWED[status]) || ['daftar'];
	if (!allowed.includes(section)) {
		const home = allowed[0] ?? '';
		redirect(303, home ? `/toko/${home}` : '/toko');
	}
	// Only the application record carries why an admin suspended the business. Without it the
	// banner still explains the state, so a failed read does not take the page down.
	const reason =
		status === 'ditangguhkan'
			? (await mitraGetApplication({ client: apiClient(event) })).data?.data.review_notes?.suspend
			: undefined;
	return { status, sections: allowed, reason: reason ?? null };
};
