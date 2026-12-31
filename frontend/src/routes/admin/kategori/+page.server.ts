import {
	catalogAdminListCategories,
	catalogCreateCategory,
	catalogDeleteCategory,
	catalogUpdateCategory
} from '#lib/api/index.js';
import { act } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await catalogAdminListCategories({ client: apiClient(event) });
	return { categories: unwrap(result).data };
};

const name = (form: FormData) => ({ name: text(form, 'name') ?? '' });
const path = (form: FormData) => ({ category_id: Number(form.get('category_id')) });

export const actions: Actions = {
	create: (event) =>
		act(event, 'Kategori ditambahkan.', (client, form) =>
			catalogCreateCategory({ client, body: name(form) })
		),
	rename: (event) =>
		act(event, 'Nama kategori diubah.', (client, form) =>
			catalogUpdateCategory({ client, path: path(form), body: name(form) })
		),
	remove: (event) =>
		act(event, 'Kategori dihapus.', (client, form) =>
			catalogDeleteCategory({ client, path: path(form) })
		)
};
