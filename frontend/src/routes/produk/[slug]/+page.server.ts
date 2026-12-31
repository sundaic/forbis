import { error, fail, redirect } from '@sveltejs/kit';
import { catalogGetProduct, catalogListProducts, supportCreateReport } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { addToCart, MAX_LINES } from '#lib/server/cart.js';
import { failed, formValues, text, unwrap } from '#lib/server/form.js';
import { clampQty, scriptJson, whatsappUrl } from '#lib/server/storefront.js';
import type { Actions, PageServerLoad, RequestEvent } from './$types';

async function product(event: Pick<RequestEvent, 'cookies' | 'getClientAddress' | 'params'>) {
	const client = apiClient(event);
	const found = await catalogGetProduct({ client, path: { slug: event.params.slug } });
	// Shaped as a 404 for anything the API will not show (K8).
	if (found.response?.status === 422) error(404, 'Produk tidak tersedia');
	return { client, product: unwrap(found).data };
}

export const load: PageServerLoad = async (event) => {
	const { client, product: item } = await product(event);
	const related = await catalogListProducts({
		client,
		query: { category: item.category.slug, limit: 6 }
	});
	const url = `${event.url.origin}/produk/${item.slug}`;
	const images = item.image_urls.length ? item.image_urls : item.image_url ? [item.image_url] : [];
	return {
		product: item,
		images,
		related: (related.data?.data ?? []).filter((other) => other.id !== item.id).slice(0, 5),
		url,
		shareUrl: `https://wa.me/?text=${encodeURIComponent(`${item.name} di Forbis: ${url}`)}`,
		chatUrl: item.business.whatsapp
			? whatsappUrl(item.business.whatsapp, `Assalamu'alaikum, saya mau tanya ${item.name}: ${url}`)
			: null,
		signedIn: Boolean(event.locals.user),
		jsonLd: scriptJson({
			'@context': 'https://schema.org',
			'@type': 'Product',
			name: item.name,
			description: item.description || undefined,
			image: images.length ? images : undefined,
			category: item.category.name,
			brand: { '@type': 'Brand', name: item.business.name },
			offers: {
				'@type': 'Offer',
				url,
				priceCurrency: 'IDR',
				price: item.price,
				availability: `https://schema.org/${item.orderable ? 'InStock' : 'OutOfStock'}`
			}
		})
	};
};

/** Puts the product in the cart; returns it, or the failure to show. */
async function add(event: RequestEvent) {
	const form = await event.request.formData();
	const { product: item } = await product(event);
	if (!item.orderable) {
		return { failure: fail(409, { message: 'Produk ini sedang tidak bisa dipesan.' }) };
	}
	if (!addToCart(event.cookies, item.slug, clampQty(form.get('qty')))) {
		const message = `Keranjang penuh (maksimal ${MAX_LINES} produk). Hapus salah satu dulu.`;
		return { failure: fail(409, { message }) };
	}
	return { item };
}

export const actions: Actions = {
	tambah: async (event) => {
		const { failure } = await add(event);
		return failure ?? { added: true };
	},
	pesan: async (event) => {
		const { failure, item } = await add(event);
		if (failure) return failure;
		redirect(303, `/checkout?usaha=${encodeURIComponent(item.business.slug)}`);
	},
	lapor: async (event) => {
		if (!event.locals.user) {
			redirect(303, `/masuk?next=${encodeURIComponent(`/produk/${event.params.slug}`)}`);
		}
		const form = await event.request.formData();
		const reason = text(form, 'reason') ?? '';
		if (reason.length < 3) {
			return fail(422, {
				message: 'Periksa lagi isian laporan.',
				errors: { reason: 'Tulis alasan minimal 3 karakter.' },
				values: formValues(form)
			});
		}
		// The id comes from the API, not from the form.
		const { client, product: item } = await product(event);
		const result = await supportCreateReport({
			client,
			body: { target_type: 'product', target_id: item.id, reason }
		});
		if (result.error || !result.data) return failed(result, form);
		return { reported: true };
	}
};
