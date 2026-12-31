import { supportAdminListDisputes, type DisputeStatus } from '#lib/api/index.js';
import { listParams } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { get, period } = listParams(event.url);
	const query = { page: period.page, status: get('status') as DisputeStatus | undefined };
	return unwrap(await supportAdminListDisputes({ client: apiClient(event), query }));
};
