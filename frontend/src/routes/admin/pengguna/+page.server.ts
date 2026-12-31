import { redirect } from '@sveltejs/kit';
import { adminCreateAdminUser, adminListUsers, type Role } from '#lib/api/index.js';
import { act, oneOf, pageNumber } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

const ROLES = ['user', 'verifikator', 'keuangan', 'superadmin'] as const;

export const load: PageServerLoad = async (event) => {
	const { url } = event;
	const disabled = oneOf(url, 'disabled', ['true', 'false']);
	const result = await adminListUsers({
		client: apiClient(event),
		query: {
			role: oneOf(url, 'role', ROLES),
			disabled: disabled && disabled === 'true',
			q: url.searchParams.get('q')?.slice(0, 100) || undefined,
			page: pageNumber(url)
		}
	});
	const { data, meta } = unwrap(result);
	return { users: data, meta };
};

export const actions: Actions = {
	create: async (event) => {
		const outcome = await act(event, 'Akun admin dibuat.', (client, form) =>
			adminCreateAdminUser({
				client,
				body: {
					name: text(form, 'name') ?? '',
					email: text(form, 'email') ?? '',
					phone: text(form, 'phone') ?? '',
					role: text(form, 'role') as Role
				}
			})
		);
		if ('success' in outcome && outcome.data) {
			redirect(303, `/admin/pengguna/${outcome.data.data.id}?baru=1`);
		}
		return outcome;
	}
};
