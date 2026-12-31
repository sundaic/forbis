import { adminListBusinesses } from '#lib/api/index.js';
import { statusLabel } from '#lib/labels.js';
import { oneOf, pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

const STATUSES = [
	'menunggu_review',
	'menunggu_ttd',
	'perlu_perbaikan',
	'aktif',
	'ditangguhkan',
	'ditolak',
	'draf',
	'berakhir'
] as const;

export const load: PageServerLoad = async (event) => {
	const { url } = event;
	const result = await adminListBusinesses({
		client: apiClient(event),
		query: {
			status: oneOf(url, 'status', STATUSES),
			q: url.searchParams.get('q')?.slice(0, 100) || undefined,
			page: pageNumber(url)
		}
	});
	const { data, meta } = unwrap(result);
	const statuses = STATUSES.map((value) => ({
		value,
		label: statusLabel('business', value).label
	}));
	return { businesses: data, meta, statuses };
};
