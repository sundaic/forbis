import { financeListRefunds, type RefundStatus } from '#lib/api/index.js';
import { listParams } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, int, period } = listParams(event.url);
	const query = {
		...period,
		status: get('status') as RefundStatus | undefined,
		business: int('business')
	};
	return unwrap(await financeListRefunds({ client: apiClient(event), query }));
};
