import { version } from '$app/env';
import { API_URL } from '$app/env/private';
import type { RequestEvent } from '@sveltejs/kit';
import { createClient } from '#lib/api/client/index.js';
import { SESSION_COOKIE } from './session.js';

const TIMEOUT_MS = 10_000;

/** One client per request: it carries that visitor's session and address. */
export function apiClient({
	cookies,
	getClientAddress
}: Pick<RequestEvent, 'cookies' | 'getClientAddress'>) {
	const token = cookies.get(SESSION_COOKIE);
	return createClient({
		baseUrl: API_URL,
		headers: {
			'X-Client': 'web',
			'X-App-Version': version,
			// Without it every web visitor would share one rate limit: this server's address.
			'X-Client-IP': getClientAddress(),
			...(token && { Authorization: `Bearer ${token}` })
		},
		fetch: (input, init) => fetch(input, { ...init, signal: AbortSignal.timeout(TIMEOUT_MS) })
	});
}
