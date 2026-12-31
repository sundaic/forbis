import {
	adminAnonymizeUser,
	adminChangeEmail,
	adminChangeRole,
	adminDisableUser,
	adminEnableUser,
	adminGetUser,
	adminRevokeUserSessions,
	adminUpdateUser,
	type Role
} from '#lib/api/index.js';
import { act, routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { text, unwrap } from '#lib/server/form.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const result = await adminGetUser({
		client: apiClient(event),
		path: { user_id: routeId(event.params.id) }
	});
	return {
		account: unwrap(result).data,
		created: event.url.searchParams.has('baru'),
		ownEmail: event.locals.user?.email
	};
};

const path = (params: { id: string }) => ({ user_id: routeId(params.id) });
const reason = (form: FormData) => ({ reason: text(form, 'reason') ?? '' });

export const actions: Actions = {
	edit: (event) =>
		act(event, 'Data pengguna disimpan.', (client, form) =>
			adminUpdateUser({
				client,
				path: path(event.params),
				body: { name: text(form, 'name'), phone: text(form, 'phone'), ...reason(form) }
			})
		),
	role: (event) =>
		act(event, 'Peran diubah dan semua sesinya dicabut.', (client, form) =>
			adminChangeRole({
				client,
				path: path(event.params),
				body: { role: text(form, 'role') as Role, ...reason(form) }
			})
		),
	disable: (event) =>
		act(event, 'Akun dinonaktifkan.', (client, form) =>
			adminDisableUser({ client, path: path(event.params), body: reason(form) })
		),
	enable: (event) =>
		act(event, 'Akun diaktifkan kembali.', (client, form) =>
			adminEnableUser({ client, path: path(event.params), body: reason(form) })
		),
	email: (event) =>
		act(event, 'Email diganti. Semua sesi dicabut.', (client, form) =>
			adminChangeEmail({
				client,
				path: path(event.params),
				body: { new_email: text(form, 'new_email') ?? '', ...reason(form) }
			})
		),
	sessions: (event) =>
		act(event, 'Semua sesi dicabut.', (client, form) =>
			adminRevokeUserSessions({ client, path: path(event.params), body: reason(form) })
		),
	anonymize: (event) =>
		act(event, 'Akun sudah dianonimkan.', (client, form) =>
			adminAnonymizeUser({ client, path: path(event.params), body: reason(form) })
		)
};
