import { fail } from '@sveltejs/kit';
import {
	orderOpenBuyerDispute,
	supportGetDispute,
	supportListDisputeMessages,
	supportPostDisputeMessage
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, file, text, unwrap, upload } from '#lib/server/form.js';
import { loadOrder, orderId } from '#lib/server/orders.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { client, order } = await loadOrder(event, event.params.id);
	if (!order.dispute) return { order, dispute: null, messages: [], meta: null };

	const page = Math.trunc(Number(event.url.searchParams.get('page')));
	const path = { order_id: order.id };
	const [dispute, messages] = await Promise.all([
		supportGetDispute({ client, path }),
		supportListDisputeMessages({
			client,
			path,
			query: { page: page >= 1 && page <= 100_000 ? page : 1, per_page: 50 }
		})
	]);
	const thread = unwrap(messages);
	return { order, dispute: unwrap(dispute).data, messages: thread.data, meta: thread.meta };
};

export const actions: Actions = {
	/** Opens the complaint; a photo becomes its first message (only messages carry files). */
	open: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const path = { order_id: orderId(event.params.id) };
		const reason = text(form, 'reason') ?? '';

		// Uploaded first, so a rejected file stops before anything changes.
		const attachment = file(form, 'attachment');
		let fileId: number | undefined;
		if (attachment) {
			const uploaded = await upload(client, attachment, 'lampiran');
			if (!uploaded.data) return failed(uploaded, form);
			fileId = uploaded.data.data.file_id;
		}
		const opened = await orderOpenBuyerDispute({ client, path, body: { reason } });
		if (!opened.data) return failed(opened, form);
		if (fileId) {
			const sent = await supportPostDisputeMessage({
				client,
				path,
				body: { body: reason, file_id: fileId }
			});
			if (!sent.data) {
				return fail(502, {
					message: 'Komplain terkirim, tetapi fotonya gagal. Kirim ulang fotonya di bawah.'
				});
			}
		}
		return { success: 'Komplain terkirim. Admin akan membantu menengahi.' };
	},
	reply: async (event) => {
		const form = await event.request.formData();
		const client = apiClient(event);
		const attachment = file(form, 'attachment');
		let fileId: number | undefined;
		if (attachment) {
			const uploaded = await upload(client, attachment, 'lampiran');
			if (!uploaded.data) return failed(uploaded, form);
			fileId = uploaded.data.data.file_id;
		}
		const result = await supportPostDisputeMessage({
			client,
			path: { order_id: orderId(event.params.id) },
			body: { body: text(form, 'body') ?? '', file_id: fileId }
		});
		return result.data ? { success: 'Pesan terkirim.' } : failed(result, form);
	}
};
