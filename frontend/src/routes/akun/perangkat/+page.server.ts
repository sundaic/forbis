import { redirect } from '@sveltejs/kit';
import { authLogoutAll, authSessionRevoke, authSessionsList } from '#lib/api/index.js';
import { failedAt, type StepState } from '#lib/server/account.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import { clearSession } from '#lib/server/session.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const page = Math.max(1, Math.trunc(Number(event.url.searchParams.get('page'))) || 1);
	const result = await authSessionsList({ client: apiClient(event), query: { page } });
	const { data, meta } = unwrap(result);
	const last = Math.max(1, Math.ceil(meta.total / meta.per_page));
	if (page > last) redirect(303, `/akun/perangkat?page=${last}`);
	return { devices: data, meta };
};

export const actions: Actions = {
	revoke: async (event) => {
		const form = await event.request.formData();
		const result = await authSessionRevoke({
			client: apiClient(event),
			path: { session_id: Number(text(form, 'id')) || 0 }
		});
		if (result.error) return failedAt('revoke', result, form);
		const state: StepState = { which: 'revoke', success: 'Perangkat sudah dikeluarkan.' };
		return state;
	},
	all: async (event) => {
		const form = await event.request.formData();
		const result = await authLogoutAll({ client: apiClient(event) });
		if (result.error) return failedAt('all', result, form);
		clearSession(event.cookies);
		redirect(303, '/masuk?pesan=keluar-semua');
	}
};
