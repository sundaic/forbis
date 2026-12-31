import { supportAdminListTickets } from '#lib/api/index.js';
import { oneOf, pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { url } = event;
	const overdue = oneOf(url, 'overdue', ['true', 'false']);
	const result = await supportAdminListTickets({
		client: apiClient(event),
		query: {
			status: oneOf(url, 'status', ['baru', 'diproses', 'menunggu_pengguna', 'selesai']),
			kind: oneOf(url, 'kind', ['pengaduan', 'keberatan', 'data_pribadi']),
			overdue: overdue && overdue === 'true',
			page: pageNumber(url)
		}
	});
	const { data, meta } = unwrap(result);
	return { tickets: data, meta };
};
