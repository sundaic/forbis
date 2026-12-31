import { fail } from '@sveltejs/kit';
import { financeOrderRefunds, financeSetRefundDestination } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import { loadOrder } from '#lib/server/orders.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { client, order } = await loadOrder(event, event.params.id);
	const refunds = unwrap(await financeOrderRefunds({ client, path: { order_id: order.id } })).data;
	return { order, refunds };
};

export const actions: Actions = {
	default: async (event) => {
		const form = await event.request.formData();
		const refundId = Number(form.get('refund_id'));
		if (!Number.isSafeInteger(refundId) || refundId <= 0) {
			return fail(400, { message: 'Permintaan tidak dikenali.' });
		}
		const result = await financeSetRefundDestination({
			client: apiClient(event),
			path: { refund_id: refundId },
			body: {
				bank_name: text(form, 'bank_name') ?? '',
				account_number: text(form, 'account_number') ?? '',
				account_holder: text(form, 'account_holder') ?? ''
			}
		});
		return result.data ? { success: 'Rekening tersimpan.' } : failed(result, form);
	}
};
