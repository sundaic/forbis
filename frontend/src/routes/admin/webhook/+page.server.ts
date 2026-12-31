import { paymentHandleWebhookEvent, paymentListWebhookEvents } from '#lib/api/index.js';
import { listParams, numeric } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { failed, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, period } = listParams(event.url);
	const handled = get('handled');
	const query = {
		page: period.page,
		outcome: get('outcome'),
		handled: handled ? handled === 'ya' : undefined
	};
	return unwrap(await paymentListWebhookEvents({ client: apiClient(event), query }));
};

export const actions: Actions = {
	handle: async (event) => {
		const form = await event.request.formData();
		const result = await paymentHandleWebhookEvent({
			client: apiClient(event),
			path: { event_id: numeric(form, 'event_id') }
		});
		if (result.error) return failed(result, form);
		return { success: 'Ditandai sudah ditangani.' };
	}
};
