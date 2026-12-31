import { paymentAdminListPayments, type PaymentStatus } from '#lib/api/index.js';
import { confirmManual, listParams } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, int, period } = listParams(event.url);
	const query = {
		...period,
		status: get('status') as PaymentStatus | undefined,
		business: int('business')
	};
	return unwrap(await paymentAdminListPayments({ client: apiClient(event), query }));
};

export const actions: Actions = { confirmManual };
