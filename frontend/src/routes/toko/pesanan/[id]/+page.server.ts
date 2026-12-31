import { error } from '@sveltejs/kit';
import {
	financeOrderRefunds,
	orderCancelSale,
	orderDisputeSale,
	orderGetSale,
	orderOffer,
	orderShip
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import { done, int } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

function orderId(value: string): number {
	const id = Number(value);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Pesanan tidak ditemukan');
	return id;
}

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const order_id = orderId(event.params.id);
	const order = unwrap(await orderGetSale({ client, path: { order_id } })).data;
	const refunds = ['komplain', 'direfund'].includes(order.status)
		? unwrap(await financeOrderRefunds({ client, path: { order_id } })).data
		: [];
	return { order, refunds };
};

export const actions: Actions = {
	offer: async (event) => {
		const form = await event.request.formData();
		const result = await orderOffer({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			body: {
				items: form
					.getAll('item_id')
					.map(Number)
					.map((id) => ({ id, price: int(form, `price_${id}`) })),
				shipping_cost: text(form, 'shipping_cost') ? int(form, 'shipping_cost') : 0,
				note: text(form, 'note') ?? null
			}
		});
		return done(result, form, 'Penawaran terkirim ke pembeli.');
	},
	ship: async (event) => {
		const form = await event.request.formData();
		const result = await orderShip({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			body: { tracking_note: text(form, 'tracking_note') ?? null }
		});
		return done(result, form, 'Status pesanan diperbarui.');
	},
	cancel: async (event) => {
		const form = await event.request.formData();
		const result = await orderCancelSale({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			body: { reason: text(form, 'reason') ?? '' }
		});
		return done(result, form, 'Pesanan dibatalkan.');
	},
	dispute: async (event) => {
		const form = await event.request.formData();
		const result = await orderDisputeSale({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			body: { reason: text(form, 'reason') ?? '' }
		});
		return done(result, form, 'Komplain terkirim. Admin akan meninjaunya.');
	}
};
