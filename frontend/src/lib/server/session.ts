import { dev } from '$app/env';
import type { Cookies } from '@sveltejs/kit';

// __Host- requires Secure, which plain-HTTP local development cannot provide.
export const SESSION_COOKIE = dev ? 'forbis_session' : '__Host-forbis_session';

const options = { path: '/', httpOnly: true, sameSite: 'lax', secure: !dev } as const;

export function setSession(cookies: Cookies, token: string, expiresAt: string): void {
	cookies.set(SESSION_COOKIE, token, { ...options, expires: new Date(expiresAt) });
}

export function clearSession(cookies: Cookies): void {
	cookies.delete(SESSION_COOKIE, options);
}

/** Only same-site paths, so a `?next=` link cannot send someone to another site. */
export function safeNext(next: string | null | undefined, fallback = '/'): string {
	return next && /^\/(?![/\\])[^\s\\]*$/.test(next) ? next : fallback;
}
