import {
	financeRefundOrder,
	orderAdminCancel,
	orderAdminComplete,
	orderAdminGet,
	type RefundFault
} from '#lib/api/index.js';
import { formatRupiah } from '#lib/format.js';
import { numeric, review } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad, RequestEvent } from './$types';

export const load: PageServerLoad = async (event) => {
	const path = { order_id: Number(event.params.id) };
	return { order: unwrap(await orderAdminGet({ client: apiClient(event), path })).data };
};

async function decide(event: RequestEvent, action: 'complete' | 'cancel' | 'refund') {
	const form = await event.request.formData();
	const path = { order_id: Number(event.params.id) };
	const reason = text(form, 'reason') ?? '';
	const client = apiClient(event);
	const title = {
		complete: 'Selesaikan pesanan dan teruskan dana ke penjual',
		cancel: 'Batalkan pesanan',
		refund: 'Refund pesanan yang sudah selesai'
	}[action];
	if (!form.has('confirm')) {
		return review(
			action,
			title,
			[
				['Pesanan', `#${path.order_id}`],
				['Nominal', formatRupiah(numeric(form, 'total'))],
				['Tujuan', text(form, 'target') ?? '-'],
				['Alasan', reason]
			],
			form
		);
	}
	const result =
		action === 'refund'
			? await financeRefundOrder({
					client,
					path,
					body: { reason, fault: text(form, 'fault') as RefundFault }
				})
			: await (action === 'complete' ? orderAdminComplete : orderAdminCancel)({
					client,
					path,
					body: { reason }
				});
	if (result.error) return failed(result, form);
	return { success: 'Keputusan tersimpan.' };
}

export const actions: Actions = {
	complete: (event) => decide(event, 'complete'),
	cancel: (event) => decide(event, 'cancel'),
	refund: (event) => decide(event, 'refund')
};
