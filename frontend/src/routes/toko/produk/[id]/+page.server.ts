import { error, redirect } from '@sveltejs/kit';
import {
	catalogAddProductImage,
	catalogCreateProduct,
	catalogDeleteProductImage,
	catalogGetMyProduct,
	catalogListCategories,
	catalogOrderProductImages,
	catalogUpdateProduct,
	type ProductKind,
	type ProductStatus
} from '#lib/api/index.js';
import type { Client } from '#lib/api/client/index.js';
import { apiClient } from '#lib/server/api.js';
import { failed, file, text, unwrap, upload } from '#lib/server/form.js';
import { done, int, moved } from '#lib/server/toko.js';
import type { Actions, PageServerLoad } from './$types';

function productId(value: string): number {
	const id = Number(value);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Produk tidak ditemukan');
	return id;
}

export const load: PageServerLoad = async (event) => {
	// The API takes product writes from an active business only, so there is no form to offer.
	if ((await event.parent()).status !== 'aktif') redirect(303, '/toko/produk');
	const client = apiClient(event);
	const [categories, product] = await Promise.all([
		catalogListCategories({ client }),
		event.params.id === 'baru'
			? null
			: catalogGetMyProduct({ client, path: { product_id: productId(event.params.id) } })
	]);
	const params = event.url.searchParams;
	return {
		categories: unwrap(categories).data,
		product: product ? unwrap(product).data : null,
		notice: params.has('salinan')
			? 'Salinan dibuat sebagai draf. Tambahkan foto lalu aktifkan.'
			: params.has('baru')
				? 'Produk tersimpan.'
				: null,
		photoFailed: params.has('foto')
	};
};

function fields(form: FormData) {
	return {
		kind: (text(form, 'kind') ?? 'produk') as ProductKind,
		name: text(form, 'name') ?? '',
		category_id: int(form, 'category_id'),
		description: text(form, 'description') ?? '',
		price: int(form, 'price'),
		price_is_from: form.has('price_is_from'),
		origin: text(form, 'origin') ?? 'Dalam negeri',
		registration_no: text(form, 'registration_no') ?? null,
		halal_cert_no: text(form, 'halal_cert_no') ?? null,
		available: form.has('available'),
		status: (text(form, 'status') ?? 'draf') as ProductStatus
	};
}

/** Uploads first, so a rejected photo leaves the product untouched. */
async function uploadPhoto(client: Client, form: FormData) {
	const photo = file(form, 'photo');
	return photo ? upload(client, photo, 'produk') : undefined;
}

export const actions: Actions = {
	save: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		if (event.params.id !== 'baru') {
			const result = await catalogUpdateProduct({
				client,
				path: { product_id: productId(event.params.id) },
				body: fields(form)
			});
			return done(result, form, 'Perubahan disimpan.');
		}
		const uploaded = await uploadPhoto(client, form);
		if (uploaded && !uploaded.data) return failed(uploaded, form);
		const created = await catalogCreateProduct({ client, body: fields(form) });
		if (created.error || !created.data) return failed(created, form);
		const id = created.data.data.id;
		let query = 'baru=1';
		if (uploaded?.data) {
			const added = await catalogAddProductImage({
				client,
				path: { product_id: id },
				body: { file_id: uploaded.data.data.file_id }
			});
			if (added.error) query += '&foto=gagal';
		}
		redirect(303, `/toko/produk/${id}?${query}`);
	},
	photo: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		const product_id = productId(event.params.id);
		const uploaded = await uploadPhoto(client, form);
		if (!uploaded) {
			return failed({
				response: new Response(null, { status: 422 }),
				error: { error: { message: 'Pilih foto dulu.' } }
			});
		}
		if (!uploaded.data) return failed(uploaded);
		const result = await catalogAddProductImage({
			client,
			path: { product_id },
			body: { file_id: uploaded.data.data.file_id }
		});
		return done(result, form, 'Foto ditambahkan.');
	},
	move: async (event) => {
		const client = apiClient(event);
		const form = await event.request.formData();
		const product_id = productId(event.params.id);
		const current = await catalogGetMyProduct({ client, path: { product_id } });
		if (!current.data) return failed(current);
		const ids = (current.data.data.images ?? []).map((image) => image.id);
		const result = await catalogOrderProductImages({
			client,
			path: { product_id },
			body: { image_ids: moved(ids, int(form, 'image_id'), form.get('to') === 'left' ? -1 : 1) }
		});
		return done(result, form, 'Urutan foto disimpan.');
	},
	removePhoto: async (event) => {
		const form = await event.request.formData();
		const result = await catalogDeleteProductImage({
			client: apiClient(event),
			path: { product_id: productId(event.params.id), image_id: int(form, 'image_id') }
		});
		return done(result, form, 'Foto dihapus.');
	}
};
