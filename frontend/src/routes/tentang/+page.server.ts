import { catalogPublicConfig } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const config = (await catalogPublicConfig({ client: apiClient(event) })).data?.data;
	return {
		ratePercent: (config?.infaq_rate_bps ?? 500) / 100,
		deadlines: config?.order_deadline_hours ?? {},
		courierDays: (config?.auto_complete_hours_courier ?? 168) / 24,
		otherDays: (config?.auto_complete_hours_other ?? 72) / 24
	};
};
