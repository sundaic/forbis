import { redirect } from '@sveltejs/kit';
import {
	catalogDeleteProduct,
	catalogDuplicateProduct,
	catalogListMyProducts,
	catalogUpdateProduct
} from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, unwrap } from '#lib/server/form.js';
import { done, int } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const params = event.url.searchParams;
	const q = params.get('q')?.trim().slice(0, 100) || undefined;
	const status = (['draf', 'aktif', 'nonaktif'] as const).find((s) => s === params.get('status'));
	const page = Math.max(1, Math.trunc(Number(params.get('page'))) || 1);
	const result = unwrap(
		await catalogListMyProducts({ client: apiClient(event), query: { q, status, page } })
	);
	return { products: result.data, meta: result.meta, q: q ?? '', filter: status ?? '' };
};

export const actions: Actions = {
	availability: async (event) => {
		const form = await event.request.formData();
		const result = await catalogUpdateProduct({
			client: apiClient(event),
			path: { product_id: int(form, 'id') },
			body: { available: form.get('available') === 'true' }
		});
		return done(result, form, 'Ketersediaan produk diperbarui.');
	},
	duplicate: async (event) => {
		const form = await event.request.formData();
		const result = await catalogDuplicateProduct({
			client: apiClient(event),
			path: { product_id: int(form, 'id') }
		});
		if (result.error || !result.data) return failed(result, form);
		redirect(303, `/toko/produk/${result.data.data.id}?salinan=1`);
	},
	delete: async (event) => {
		const form = await event.request.formData();
		const result = await catalogDeleteProduct({
			client: apiClient(event),
			path: { product_id: int(form, 'id') }
		});
		return done(result, form, 'Produk dihapus.');
	}
};
