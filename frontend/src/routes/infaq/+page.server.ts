import { redirect } from '@sveltejs/kit';
import { catalogPublicConfig, financeInfaqSummary } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

const PER_PAGE = 10;

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const page = Math.max(1, Math.trunc(Number(event.url.searchParams.get('page'))) || 1);
	const [summary, config] = await Promise.all([
		financeInfaqSummary({ client, query: { page, per_page: PER_PAGE } }),
		catalogPublicConfig({ client })
	]);
	const infaq = unwrap(summary).data;
	const last = Math.max(1, Math.ceil(infaq.disbursement_count / PER_PAGE));
	if (page > last) redirect(303, `/infaq?page=${last}`);
	return {
		infaq,
		meta: { page, per_page: PER_PAGE, total: infaq.disbursement_count },
		ratePercent: (config.data?.data.infaq_rate_bps ?? 500) / 100
	};
};
