import {
	catalogAdminGetProduct,
	catalogRestoreProduct,
	catalogTakedownProduct,
	catalogVerifyProductHalal
} from '#lib/api/index.js';
import { act, routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await catalogAdminGetProduct({
		client: apiClient(event),
		path: { product_id: routeId(event.params.id) }
	});
	return { product: unwrap(result).data };
};

const path = (params: { id: string }) => ({ product_id: routeId(params.id) });

export const actions: Actions = {
	takedown: (event) =>
		act(event, 'Produk diturunkan dari katalog.', (client, form) =>
			catalogTakedownProduct({
				client,
				path: path(event.params),
				body: { reason: text(form, 'reason') ?? '' }
			})
		),
	restore: (event) =>
		act(event, 'Produk dipulihkan.', (client) =>
			catalogRestoreProduct({ client, path: path(event.params) })
		),
	halal: (event) =>
		act(event, 'Status sertifikat halal disimpan.', (client, form) =>
			catalogVerifyProductHalal({
				client,
				path: path(event.params),
				body: { verified: form.get('verified') === 'true', reason: text(form, 'reason') }
			})
		)
};
