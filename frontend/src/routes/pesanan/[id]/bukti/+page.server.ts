import { paymentListPayments } from '#lib/api/index.js';
import { unwrap } from '#lib/server/form.js';
import { loadOrder } from '#lib/server/orders.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { client, order } = await loadOrder(event, event.params.id);
	const rows = unwrap(
		await paymentListPayments({ client, path: { order_id: order.id }, query: { per_page: 100 } })
	).data;
	// The oldest success is the one that paid the order; later ones are duplicates to refund.
	return { order, payment: rows.findLast((row) => row.status === 'success') ?? null };
};
