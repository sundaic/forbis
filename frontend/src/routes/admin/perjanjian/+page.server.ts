import { adminListAgreements } from '#lib/api/index.js';
import { pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await adminListAgreements({
		client: apiClient(event),
		query: { page: pageNumber(event.url) }
	});
	const { data, meta } = unwrap(result);
	return { versions: data, meta };
};
