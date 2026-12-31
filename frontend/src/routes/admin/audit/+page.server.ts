import { supportAdminListAuditLogs } from '#lib/api/index.js';
import { pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const params = event.url.searchParams;
	const date = (name: string) =>
		/^\d{4}-\d{2}-\d{2}$/.test(params.get(name) ?? '') ? params.get(name) : undefined;
	const result = await supportAdminListAuditLogs({
		client: apiClient(event),
		query: {
			actor_id: Number(params.get('actor_id')) || undefined,
			action: params.get('action')?.trim().slice(0, 60) || undefined,
			from: date('from'),
			to: date('to'),
			page: pageNumber(event.url),
			per_page: 30
		}
	});
	const { data, meta } = unwrap(result);
	return { logs: data, meta };
};
