import { fail } from '@sveltejs/kit';
import { catalogGetProduct, type ProductDetail } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { readCart, writeCart, type CartLine } from '#lib/server/cart.js';
import { clampQty } from '#lib/server/storefront.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const lines = readCart(event.cookies);
	const results = await Promise.all(
		lines.map(async (line) => {
			const result = await catalogGetProduct({ client, path: { slug: line.slug } });
			return { ...line, product: result.data?.data, status: result.response?.status };
		})
	);
	const found = results.filter(
		(row): row is CartLine & { product: ProductDetail; status: number } => Boolean(row.product)
	);
	const missing = results.filter((row) => !row.product);

	const groups = [...new Set(found.map((row) => row.product.business.slug))].map((slug) => {
		const items = found.filter((row) => row.product.business.slug === slug);
		return {
			business: items[0].product.business,
			items: items.map(({ qty, product }) => ({
				slug: product.slug,
				name: product.name,
				image: product.image_url,
				price: product.price,
				priceIsFrom: product.price_is_from,
				orderable: product.orderable,
				available: product.available,
				qty
			})),
			subtotal: items.reduce(
				(sum, row) => sum + (row.product.orderable ? row.product.price * row.qty : 0),
				0
			),
			blocked: items.some((row) => !row.product.orderable)
		};
	});

	return {
		groups,
		// 404 means the product is gone; anything else may work again later.
		gone: missing.filter((row) => row.status === 404).map((row) => row.slug),
		failedSlugs: missing.filter((row) => row.status !== 404).map((row) => row.slug)
	};
};

export const actions: Actions = {
	ubah: async ({ request, cookies }) => {
		const form = await request.formData();
		const slug = form.get('slug');
		const lines = readCart(cookies);
		if (!lines.some((line) => line.slug === slug)) {
			return fail(404, { message: 'Produk itu sudah tidak ada di keranjang.' });
		}
		const qty = clampQty(Number(form.get('qty')) + Number(form.get('step') ?? 0));
		writeCart(
			cookies,
			lines.map((line) => (line.slug === slug ? { slug: line.slug, qty } : line))
		);
	},
	hapus: async ({ request, cookies }) => {
		const form = await request.formData();
		const slugs = form.getAll('slug');
		const lines = readCart(cookies);
		const kept = lines.filter((line) => !slugs.includes(line.slug));
		if (kept.length === lines.length) {
			return fail(404, { message: 'Produk itu sudah tidak ada di keranjang.' });
		}
		writeCart(cookies, kept);
	}
};
