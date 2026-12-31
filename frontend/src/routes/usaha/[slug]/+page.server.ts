import { error, redirect } from '@sveltejs/kit';
import { catalogGetBusiness, catalogListProducts } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import { whatsappUrl } from '#lib/server/storefront.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const { slug } = event.params;
	const found = await catalogGetBusiness({ client, path: { slug } });
	if (found.response?.status === 422) error(404, 'Usaha tidak tersedia');
	const business = unwrap(found).data;
	const cursor = event.url.searchParams.get('cursor') || undefined;
	const products = await catalogListProducts({
		client,
		query: { business: business.slug, cursor, limit: 20 }
	});
	// A hand-edited cursor is not a broken store: start again from the first page.
	if (cursor && products.response?.status === 422) redirect(303, `/usaha/${business.slug}`);
	return {
		business,
		url: `${event.url.origin}/usaha/${business.slug}`,
		chatUrl: business.whatsapp
			? whatsappUrl(business.whatsapp, `Assalamu'alaikum ${business.name}, saya lihat dari Forbis.`)
			: null,
		products: products.data?.data ?? null,
		nextCursor: products.data?.meta.next_cursor ?? null
	};
};
