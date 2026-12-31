import { redirect } from '@sveltejs/kit';
import { authTotpVerify } from '#lib/api/index.js';
import {
	deviceName,
	failedAt,
	nextOf,
	requestCode,
	signInLoad,
	TOTP_COOKIE,
	TOTP_COOKIE_OPTIONS,
	verifyCode
} from '#lib/server/account.js';
import { apiClient } from '#lib/server/api.js';
import { text } from '#lib/server/form.js';
import { setSession } from '#lib/server/session.js';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => ({
	...(await signInLoad(event)),
	totp: event.cookies.get(TOTP_COOKIE) !== undefined,
	notice: event.url.searchParams.get('pesan')
});

export const actions: Actions = {
	request: (event) => requestCode(event, false),
	verify: verifyCode,
	totp: async (event) => {
		const challenge = event.cookies.get(TOTP_COOKIE);
		// The cookie lives as long as the challenge; without it, start over.
		if (!challenge) redirect(303, `/masuk?next=${encodeURIComponent(nextOf(event.url))}`);
		const form = await event.request.formData();
		const result = await authTotpVerify({
			client: apiClient(event),
			body: {
				device_name: deviceName(event.request),
				challenge,
				code: text(form, 'code')?.replace(/\s/g, '') ?? ''
			}
		});
		if (result.error || !result.data) {
			// An expired challenge cannot be retried: start over from the email.
			if (result.response?.status === 401 && !isWrongCode(result.error)) {
				event.cookies.delete(TOTP_COOKIE, TOTP_COOKIE_OPTIONS);
			}
			return failedAt('totp', result, form);
		}
		const session = result.data.data;
		event.cookies.delete(TOTP_COOKIE, TOTP_COOKIE_OPTIONS);
		setSession(event.cookies, session.token, session.expires_at);
		const next = nextOf(event.url);
		redirect(303, next === '/' ? '/admin' : next);
	},
	cancel: ({ cookies, url }) => {
		cookies.delete(TOTP_COOKIE, TOTP_COOKIE_OPTIONS);
		redirect(303, `/masuk?next=${encodeURIComponent(nextOf(url))}`);
	}
};

function isWrongCode(error: unknown): boolean {
	return (error as { error?: { code?: string } } | undefined)?.error?.code === 'TOTP_INVALID';
}
