import { financeListLedger, type Account } from '#lib/api/index.js';
import { listParams } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, int, period } = listParams(event.url);
	const query = {
		...period,
		account: get('account') as Account | undefined,
		business: int('business')
	};
	return unwrap(await financeListLedger({ client: apiClient(event), query }));
};
