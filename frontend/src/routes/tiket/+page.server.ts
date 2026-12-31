import { redirect } from '@sveltejs/kit';
import { supportListTickets } from '#lib/api/index.js';
import { parseStatus } from '#lib/components/account/tickets.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const status = parseStatus(event.url.searchParams.get('status'));
	const page = Math.max(1, Math.trunc(Number(event.url.searchParams.get('page'))) || 1);
	const result = await supportListTickets({ client: apiClient(event), query: { page, status } });
	const { data, meta } = unwrap(result);
	const last = Math.max(1, Math.ceil(meta.total / meta.per_page));
	if (page > last) redirect(303, `/tiket?page=${last}${status ? `&status=${status}` : ''}`);
	return { tickets: data, meta, status };
};
