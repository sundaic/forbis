import { redirect } from '@sveltejs/kit';
import { catalogGetProduct, orderCreate, type DeliveryMethod } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { readCart, writeCart } from '#lib/server/cart.js';
import { failed, text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const client = apiClient(event);
	const slug = event.url.searchParams.get('usaha') ?? '';
	const lines = readCart(event.cookies);
	const results = await Promise.all(
		lines.map(async (line) => ({
			line,
			result: await catalogGetProduct({ client, path: { slug: line.slug } })
		}))
	);
	let missing = 0;
	const items = results.flatMap(({ line, result }) => {
		if (result.response?.status === 404) {
			missing += 1;
			return [];
		}
		const product = unwrap(result).data;
		return product.business.slug === slug ? [{ ...product, qty: line.qty }] : [];
	});

	const me = event.locals.user;
	return {
		items,
		missing,
		// Kept across a failed submit (form.values), so a retry can never create a second order.
		clientKey: crypto.randomUUID(),
		recipient: {
			name: me?.name ?? '',
			phone: me?.phone ?? '',
			address: [me?.address, me?.city, me?.postal_code].filter(Boolean).join(', ')
		}
	};
};

export const actions: Actions = {
	default: async (event) => {
		const form = await event.request.formData();
		const lines = form.getAll('item').flatMap((value) => {
			const match =
				typeof value === 'string' && /^(\d{1,15}):(\d{1,3}):([a-z0-9-]{1,150})$/.exec(value);
			return match ? [{ product_id: Number(match[1]), qty: Number(match[2]), slug: match[3] }] : [];
		});
		const result = await orderCreate({
			client: apiClient(event),
			body: {
				client_key: text(form, 'client_key') ?? '',
				items: lines.map(({ product_id, qty }) => ({ product_id, qty })),
				delivery_method: text(form, 'delivery_method') as DeliveryMethod,
				recipient_name: text(form, 'recipient_name') ?? '',
				recipient_phone: text(form, 'recipient_phone') ?? '',
				address: text(form, 'address'),
				note: text(form, 'note')
			}
		});
		if (!result.data) return failed(result, form);
		const ordered = new Set(lines.map((line) => line.slug));
		writeCart(
			event.cookies,
			readCart(event.cookies).filter((line) => !ordered.has(line.slug))
		);
		redirect(303, `/pesanan/${result.data.data.id}?baru=1`);
	}
};
