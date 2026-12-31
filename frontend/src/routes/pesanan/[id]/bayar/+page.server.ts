import { fail, redirect } from '@sveltejs/kit';
import {
	catalogPublicConfig,
	paymentCheckPayment,
	paymentCreatePayment,
	paymentListPayments,
	paymentUploadProof
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, file, text, unwrap, upload } from '#lib/server/form.js';
import { loadOrder, orderId } from '#lib/server/orders.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	event.depends('app:payment');
	const { client, order } = await loadOrder(event, event.params.id);
	// Paid, cancelled or not yet agreed: the order page tells that story.
	if (order.status !== 'menunggu_bayar') redirect(303, `/pesanan/${order.id}`);

	const [config, payments] = await Promise.all([
		catalogPublicConfig({ client }),
		paymentListPayments({ client, path: { order_id: order.id }, query: { per_page: 10 } })
	]);
	const rows = unwrap(payments).data;
	// Newest one the buyer could have paid; a failed QR request never got a transaction.
	const latest = rows.find((row) => row.transaction_id || row.status === 'pending') ?? null;
	let state: 'none' | 'creating' | 'qr' | 'expired' | 'received' = 'none';
	if (latest?.status === 'success') state = 'received';
	else if (latest?.status === 'pending' && Date.parse(latest.expired_at) > Date.now()) {
		state = latest.qr_url ? 'qr' : 'creating';
	} else if (latest?.transaction_id) state = 'expired';

	return { order, payment: latest, state, enabled: unwrap(config).data.payments_enabled };
};

export const actions: Actions = {
	create: async (event) => {
		const result = await paymentCreatePayment({
			client: apiClient(event),
			path: { order_id: orderId(event.params.id) }
		});
		return result.data ? { created: true } : failed(result);
	},
	check: async (event) => {
		const id = orderId(event.params.id);
		const result = await paymentCheckPayment({
			client: apiClient(event),
			path: { order_id: id }
		});
		if (!result.data) return failed(result);
		if (result.data.data.status === 'success') redirect(303, `/pesanan/${id}`);
		return { checked: true };
	},
	proof: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const image = file(form, 'proof');
		if (!image) {
			const message = 'Pilih foto atau tangkapan layar bukti bayar.';
			return fail(422, { message, proofError: true });
		}
		const uploaded = await upload(client, image, 'bukti');
		if (!uploaded.data) return failed(uploaded, form);
		const result = await paymentUploadProof({
			client,
			path: { order_id: orderId(event.params.id) },
			body: { file_id: uploaded.data.data.file_id, note: text(form, 'note') }
		});
		return result.data ? { proofSent: true } : failed(result, form);
	}
};
