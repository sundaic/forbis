import {
	catalogListBusinesses,
	catalogListCategories,
	catalogListProducts
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const [categories, products, businesses] = await Promise.all([
		catalogListCategories({ client }),
		catalogListProducts({ client, query: { limit: 10 } }),
		catalogListBusinesses({ client, query: { per_page: 4 } })
	]);
	return {
		categories: categories.data?.data ?? [],
		// null: the catalog could not be loaded, which is not the same as an empty one.
		products: products.data?.data ?? null,
		businesses: businesses.data?.data ?? []
	};
};
