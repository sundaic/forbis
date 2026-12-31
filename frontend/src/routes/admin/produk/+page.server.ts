import { catalogAdminListProducts } from '#lib/api/index.js';
import { oneOf, pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { url } = event;
	const takenDown = oneOf(url, 'taken_down', ['true', 'false']);
	const result = await catalogAdminListProducts({
		client: apiClient(event),
		query: {
			q: url.searchParams.get('q')?.slice(0, 100) || undefined,
			status: oneOf(url, 'status', ['draf', 'aktif', 'nonaktif']),
			taken_down: takenDown && takenDown === 'true',
			business_id: Number(url.searchParams.get('business_id')) || undefined,
			page: pageNumber(url)
		}
	});
	const { data, meta } = unwrap(result);
	return { products: data, meta };
};
