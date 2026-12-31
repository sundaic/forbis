import { fail, redirect, type RequestEvent } from '@sveltejs/kit';
import { authLegalGet, authOtpRequest, authOtpVerify } from '#lib/api/index.js';
import type { Client } from '#lib/api/client/index.js';
import { deviceLabel } from '#lib/components/account/device.js';
import type { FormState } from '#lib/forms.js';
import { apiClient } from './api.js';
import { apiError, formValues, text, unwrap, type ApiResult } from './form.js';
import { safeNext, setSession } from './session.js';

/** `form` on pages with several forms or steps: `which` says whose result it is. */
export type StepState = FormState & {
	which: string;
	success?: string;
	step?: 'code';
	retryAfter?: number;
};

// One-time codes are never echoed back into the page.
const SECRET_FIELDS = ['code', 'old_code', 'new_code'];

export function safeValues(form: FormData): Record<string, string> {
	const values = formValues(form);
	return Object.fromEntries(Object.entries(values).filter(([k]) => !SECRET_FIELDS.includes(k)));
}

export function failedAt(
	which: string,
	result: ApiResult<unknown>,
	form: FormData,
	step?: StepState['step']
) {
	const { status, ...problem } = apiError(result);
	const state: StepState = { ...problem, which, step, values: safeValues(form) };
	return fail(status >= 400 ? status : 502, state);
}

/** A check this server makes itself, shaped like an API validation error. */
export function invalidAt(which: string, form: FormData, errors: Record<string, string>) {
	const state: StepState = {
		which,
		errors,
		message: 'Periksa lagi isian yang ditandai.',
		values: safeValues(form)
	};
	return fail(422, state);
}

// The admin's half-finished sign in; lives as long as the API's challenge.
export const TOTP_COOKIE = 'forbis_totp';
export const TOTP_COOKIE_OPTIONS = {
	path: '/masuk',
	httpOnly: true,
	sameSite: 'strict',
	maxAge: 5 * 60
} as const;

async function legalVersions(client: Client) {
	const [terms, privacy] = await Promise.all([
		authLegalGet({ client, path: { name: 'terms' } }),
		authLegalGet({ client, path: { name: 'privacy' } })
	]);
	return { terms: unwrap(terms).data.version, privacy: unwrap(privacy).data.version };
}

/** Stored with the session: the API only sees this server's user agent. */
export const deviceName = (request: Request) =>
	deviceLabel(request.headers.get('user-agent') ?? '');

export const nextOf = (url: URL) => safeNext(url.searchParams.get('next'));

export async function signInLoad(event: RequestEvent) {
	const next = nextOf(event.url);
	if (event.locals.user) redirect(303, next);
	return { next, versions: await legalVersions(apiClient(event)) };
}

export async function requestCode(event: RequestEvent, register: boolean) {
	const form = await event.request.formData();
	// Set by the resend button, so a refused resend stays on the code step.
	const step = form.get('step') === 'code' ? 'code' : undefined;
	const name = text(form, 'name');
	if (register && !step) {
		const errors: Record<string, string> = {};
		if (!name) errors.name = 'Nama wajib diisi';
		if (!form.get('setuju')) errors.setuju = 'Setujui syarat dan kebijakan privasi dulu';
		if (Object.keys(errors).length) return invalidAt('request', form, errors);
	}
	const result = await authOtpRequest({
		client: apiClient(event),
		body: { email: text(form, 'email') ?? '', name, phone: text(form, 'phone') }
	});
	if (result.error || !result.data) return failedAt('request', result, form, step);
	const state: StepState = {
		which: 'request',
		step: 'code',
		success: step ? 'Kode baru sudah dikirim.' : undefined,
		retryAfter: result.data.data.retry_after,
		values: safeValues(form)
	};
	return state;
}

export async function verifyCode(event: RequestEvent) {
	const form = await event.request.formData();
	const result = await authOtpVerify({
		client: apiClient(event),
		body: {
			email: text(form, 'email') ?? '',
			device_name: deviceName(event.request),
			code: text(form, 'code')?.replace(/\s/g, '') ?? '',
			terms_version: text(form, 'terms_version') ?? '',
			privacy_version: text(form, 'privacy_version') ?? ''
		}
	});
	if (result.error || !result.data) return failedAt('verify', result, form, 'code');
	const next = nextOf(event.url);
	const session = result.data.data;
	if ('challenge' in session) {
		event.cookies.set(TOTP_COOKIE, session.challenge, TOTP_COOKIE_OPTIONS);
		redirect(303, `/masuk?next=${encodeURIComponent(next)}`);
	}
	setSession(event.cookies, session.token, session.expires_at);
	redirect(303, next);
}
