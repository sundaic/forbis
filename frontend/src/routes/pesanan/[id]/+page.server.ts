import {
	financeOrderRefunds,
	orderAcceptOffer,
	orderCancel,
	orderComplete,
	orderExtendDeadline,
	orderUpdateOrder
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap, type ApiResult } from '#lib/server/form.js';
import { loadOrder, orderId } from '#lib/server/orders.js';
import type { Actions, PageServerLoad, RequestEvent } from './$types';

export const load: PageServerLoad = async (event) => {
	const { client, order } = await loadOrder(event, event.params.id);
	const refunds = unwrap(await financeOrderRefunds({ client, path: { order_id: order.id } })).data;
	return { order, refunds, isNew: event.url.searchParams.has('baru') };
};

type Call = (options: {
	client: ReturnType<typeof apiClient>;
	path: { order_id: number };
}) => Promise<ApiResult<unknown>>;

/** An action that needs nothing but the order number. */
function simple(call: Call, success: string) {
	return async (event: RequestEvent) => {
		const path = { order_id: orderId(event.params.id) };
		const result = await call({ client: apiClient(event), path });
		return result.data ? { success } : failed(result);
	};
}

export const actions: Actions = {
	update: async (event) => {
		const form = await event.request.formData();
		const result = await orderUpdateOrder({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			body: {
				recipient_name: text(form, 'recipient_name'),
				recipient_phone: text(form, 'recipient_phone'),
				address: text(form, 'address') ?? null
			}
		});
		return result.data ? { success: 'Data penerima disimpan.' } : failed(result, form);
	},
	accept: async (event) => {
		const form = await event.request.formData();
		const result = await orderAcceptOffer({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) },
			// The version the buyer actually saw: a newer offer is refused by the API.
			body: { offer_version: Number(form.get('offer_version')) }
		});
		return result.data
			? { success: 'Penawaran disetujui. Silakan lanjut membayar.' }
			: failed(result, form);
	},
	cancel: simple(orderCancel, 'Pesanan dibatalkan.'),
	extend: simple(orderExtendDeadline, 'Batas waktu diperpanjang.'),
	complete: simple(orderComplete, 'Alhamdulillah, pesanan selesai. Jazakumullahu khairan.')
};
