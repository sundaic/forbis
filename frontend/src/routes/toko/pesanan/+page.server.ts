import { orderListSales, type OrderStatus } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

const STATUSES: readonly OrderStatus[] = [
	'diajukan',
	'ditawarkan',
	'menunggu_bayar',
	'dibayar',
	'dikirim',
	'komplain',
	'selesai',
	'direfund',
	'batal'
];

export const load: PageServerLoad = async (event) => {
	const params = event.url.searchParams;
	const status = STATUSES.find((s) => s === params.get('status'));
	const q = params.get('q')?.trim().slice(0, 100) || undefined;
	const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1);
	const result = unwrap(
		await orderListSales({ client: apiClient(event), query: { status, q, page } })
	);
	return {
		orders: result.data,
		meta: result.meta,
		filter: status ?? '',
		q: q ?? '',
		statuses: STATUSES
	};
};
