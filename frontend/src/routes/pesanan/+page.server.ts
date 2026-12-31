import { redirect } from '@sveltejs/kit';
import { orderListOrders, type OrderStatus } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

const STATUSES: readonly OrderStatus[] = [
	'diajukan',
	'ditawarkan',
	'menunggu_bayar',
	'dibayar',
	'dikirim',
	'selesai',
	'komplain',
	'direfund',
	'batal'
];

export const load: PageServerLoad = async (event) => {
	const status = STATUSES.find((value) => value === event.url.searchParams.get('status'));
	const raw = Math.trunc(Number(event.url.searchParams.get('page')));
	const page = raw >= 1 && raw <= 100_000 ? raw : 1;
	const result = unwrap(
		await orderListOrders({
			client: apiClient(event),
			query: { status, page, per_page: 10 }
		})
	);
	// A page past the end (an old link) is not an empty list: go to the last page.
	const last = Math.max(1, Math.ceil(result.meta.total / result.meta.per_page));
	if (page > last) redirect(303, `/pesanan?page=${last}${status ? `&status=${status}` : ''}`);
	return { orders: result.data, meta: result.meta, status, statuses: STATUSES };
};
