import { error, fail } from '@sveltejs/kit';
import { filesUpload, type FileKind } from '#lib/api/index.js';
import type { Client } from '#lib/api/client/index.js';
import type { FormState } from '#lib/forms.js';

/** What every SDK call resolves to. */
export interface ApiResult<T> {
	data?: T;
	error?: unknown;
	response?: Response;
}

interface ErrorBody {
	error?: { code?: string; message?: string; details?: Record<string, string[]> | null };
}

export interface ApiError {
	status: number;
	code: string;
	message: string;
	errors: Record<string, string>;
}

export function apiError(result: ApiResult<unknown>): ApiError {
	const body = (result.error as ErrorBody | undefined)?.error;
	const errors = Object.entries(body?.details ?? {}).map(
		([field, messages]) => [field, Array.isArray(messages) ? messages.join('. ') : ''] as const
	);
	return {
		status: result.response?.status ?? 502,
		code: body?.code ?? 'UNREACHABLE',
		message: body?.message ?? 'Layanan sedang tidak bisa dihubungi. Coba lagi.',
		errors: Object.fromEntries(errors)
	};
}

/** For `load`: the response envelope, or the error page. */
export function unwrap<T>(result: ApiResult<T>): T {
	if (result.data !== undefined && !result.error) return result.data;
	const { status, message } = apiError(result);
	error(status >= 400 ? status : 502, message);
}

/** For actions: what the form needs to show the failure and keep what was typed. */
export function failed(result: ApiResult<unknown>, form?: FormData) {
	const { status, ...problem } = apiError(result);
	const state: FormState = { ...problem, values: form ? formValues(form) : {} };
	return fail(status >= 400 ? status : 502, state);
}

/** Typed text fields, to refill a form. One-time codes are never echoed. */
export function formValues(form: FormData): Record<string, string> {
	return Object.fromEntries(
		[...form].filter(
			(entry): entry is [string, string] => typeof entry[1] === 'string' && entry[0] !== 'code'
		)
	);
}

/** Trimmed text of a field; empty means not given. */
export function text(form: FormData, name: string): string | undefined {
	const value = form.get(name);
	return typeof value === 'string' && value.trim() ? value.trim() : undefined;
}

/** A chosen file, or undefined when the file input was left empty. */
export function file(form: FormData, name: string): File | undefined {
	const value = form.get(name);
	return value instanceof File && value.size > 0 ? value : undefined;
}

/** Forwards a browser upload to the API and returns its `file_id` in `data.data`. */
export function upload(client: Client, content: File, kind: FileKind) {
	return filesUpload({ client, body: { file: content, kind } });
}
