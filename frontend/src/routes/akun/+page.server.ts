import { redirect } from '@sveltejs/kit';
import {
	authConsentAdd,
	authEmailConfirm,
	authEmailRequest,
	authMeDelete,
	authMeUpdate,
	type ConsentDoc
} from '#lib/api/index.js';
import { failedAt, invalidAt, safeValues, type StepState } from '#lib/server/account.js';
import { apiClient } from '#lib/server/api.js';
import { text } from '#lib/server/form.js';
import { clearSession } from '#lib/server/session.js';
import type { Actions, PageServerLoad } from './$types';

// The guard in hooks.server.ts guarantees a signed-in user here.
export const load: PageServerLoad = ({ locals }) => ({ me: locals.user! });

export const actions: Actions = {
	profile: async (event) => {
		const form = await event.request.formData();
		const result = await authMeUpdate({
			client: apiClient(event),
			body: {
				name: text(form, 'name') ?? null,
				phone: text(form, 'phone') ?? null,
				address: text(form, 'address') ?? null,
				city: text(form, 'city') ?? null,
				postal_code: text(form, 'postal_code') ?? null
			}
		});
		if (result.error || !result.data) return failedAt('profile', result, form);
		// The page shows what the API stored (e.g. the normalised phone number).
		event.locals.user = result.data.data;
		const state: StepState = { which: 'profile', success: 'Profil tersimpan.' };
		return state;
	},
	consent: async (event) => {
		const form = await event.request.formData();
		const result = await authConsentAdd({
			client: apiClient(event),
			body: {
				document: text(form, 'document') as ConsentDoc,
				version: text(form, 'version') ?? ''
			}
		});
		if (result.error || !result.data) return failedAt('consent', result, form);
		event.locals.user = result.data.data;
		const state: StepState = { which: 'consent', success: 'Persetujuan tersimpan.' };
		return state;
	},
	emailRequest: async (event) => {
		const form = await event.request.formData();
		const step = form.get('step') === 'code' ? 'code' : undefined;
		const result = await authEmailRequest({
			client: apiClient(event),
			body: { new_email: text(form, 'new_email') ?? '' }
		});
		if (result.error || !result.data) return failedAt('email', result, form, step);
		const state: StepState = {
			which: 'email',
			step: 'code',
			success: step ? 'Kode baru sudah dikirim.' : undefined,
			retryAfter: result.data.data.retry_after,
			values: safeValues(form)
		};
		return state;
	},
	emailConfirm: async (event) => {
		const form = await event.request.formData();
		const result = await authEmailConfirm({
			client: apiClient(event),
			body: { old_code: text(form, 'old_code') ?? '', new_code: text(form, 'new_code') ?? '' }
		});
		if (result.error || !result.data) return failedAt('email', result, form, 'code');
		// The API signs every device out after an email change.
		clearSession(event.cookies);
		redirect(303, '/masuk?pesan=email-diganti&next=%2Fakun');
	},
	delete: async (event) => {
		const form = await event.request.formData();
		if (!form.get('yakin')) {
			return invalidAt('delete', form, { yakin: 'Centang dulu kotak persetujuan' });
		}
		const result = await authMeDelete({ client: apiClient(event) });
		if (result.error || !result.data) return failedAt('delete', result, form);
		clearSession(event.cookies);
		redirect(303, '/masuk?pesan=akun-dihapus');
	}
};
