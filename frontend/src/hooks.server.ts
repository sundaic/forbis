import { dev } from '$app/env';
import { error, redirect } from '@sveltejs/kit';
import type { Handle } from '@sveltejs/kit/hooks';
import { authMeGet } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { clearSession, SESSION_COOKIE } from '#lib/server/session.js';

// Guarded here, not in layouts: a layout load does not run before a form action.
const SIGNED_IN = /^\/(akun|pesanan|checkout|tiket|toko|admin|berkas)(\/|$)/;

export const handle: Handle = async ({ event, resolve }) => {
	event.locals.user = null;
	const hasSession = event.cookies.get(SESSION_COOKIE) !== undefined;
	// Set when the account could not be checked (rate limit, API down): that is not "signed out".
	let unchecked: number | null = null;
	if (hasSession) {
		const me = await authMeGet({ client: apiClient(event) });
		if (me.response?.status === 401) clearSession(event.cookies);
		else if (!me.data) unchecked = me.response?.status ?? 502;
		event.locals.user = me.data?.data ?? null;
	}

	const path = event.url.pathname;
	if (SIGNED_IN.test(path)) {
		if (unchecked) error(unchecked, 'Layanan sedang sibuk. Coba lagi sebentar.');
		if (!event.locals.user) {
			redirect(303, `/masuk?next=${encodeURIComponent(path + event.url.search)}`);
		}
		// Not 403: the admin area does not announce itself to ordinary accounts.
		if (/^\/admin(\/|$)/.test(path) && event.locals.user.role === 'user') {
			error(404, 'Halaman tidak ditemukan');
		}
	}

	const response = await resolve(event);
	response.headers.set('X-Content-Type-Options', 'nosniff');
	response.headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
	response.headers.set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');
	if (!dev) {
		response.headers.set('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
	}
	// Anything rendered for a signed-in visitor holds personal data.
	if (hasSession) {
		response.headers.set('Cache-Control', 'private, no-store');
	}
	return response;
};
