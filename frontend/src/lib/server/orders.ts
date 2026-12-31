import { error, type RequestEvent } from '@sveltejs/kit';
import { orderGetOrder } from '#lib/api/index.js';
import { apiClient } from './api.js';
import { unwrap } from './form.js';

type Event = Pick<RequestEvent, 'cookies' | 'getClientAddress'>;

export function orderId(param: string | undefined): number {
	if (!param || !/^[1-9]\d{0,14}$/.test(param)) error(404, 'Pesanan tidak ditemukan');
	return Number(param);
}

/** The signed-in buyer's own order, or the error page. */
export async function loadOrder(event: Event, param: string | undefined) {
	const client = apiClient(event);
	const id = orderId(param);
	const order = unwrap(await orderGetOrder({ client, path: { order_id: id } })).data;
	return { client, order };
}
