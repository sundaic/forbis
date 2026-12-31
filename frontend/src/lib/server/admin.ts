import { error, fail, type RequestEvent } from '@sveltejs/kit';
import type { Client } from '#lib/api/client/index.js';
import { apiClient } from './api.js';
import { failed, text, type ApiResult } from './form.js';

/**
 * Runs one admin form action. `form_id` names the form that was sent (see ActionForm), so
 * the answer is shown next to it and not on every form with the same field names.
 */
export async function act<T>(
	event: RequestEvent,
	success: string,
	call: (client: Client, form: FormData) => Promise<ApiResult<T>>
) {
	const form = await event.request.formData();
	const id = text(form, 'form_id') ?? '';
	const result = await call(apiClient(event), form);
	if (result.error || !result.response?.ok) {
		// One-time codes are never echoed back.
		form.delete('otp_code');
		const failure = failed(result, form);
		return fail(failure.status, { ...failure.data, id, success: undefined });
	}
	return { id, success, data: result.data };
}

/** A route `[id]`; anything else is a page that does not exist. */
export function routeId(value: string | undefined): number {
	const id = Number(value);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Halaman tidak ditemukan');
	return id;
}

export function pageNumber(url: URL): number {
	const page = Number(url.searchParams.get('page'));
	return Number.isSafeInteger(page) && page > 0 ? page : 1;
}

/** A filter from the address bar, kept only when it is one of the known values. */
export function oneOf<const T extends string>(
	url: URL,
	name: string,
	values: readonly T[]
): T | undefined {
	const value = url.searchParams.get(name);
	return values.find((known) => known === value);
}
