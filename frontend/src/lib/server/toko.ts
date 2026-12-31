import type { FileKind } from '#lib/api/index.js';
import type { Client } from '#lib/api/client/index.js';
import { failed, file, text, upload, type ApiResult } from './form.js';

/** End of a form action: the failure with what was typed, or a success message. */
export function done(result: ApiResult<unknown>, form: FormData, success: string) {
	return result.error || !result.data ? failed(result, form) : { success };
}

/** Whole number from a field ("15.000" allowed). NaN is sent as null, which the API rejects. */
export function int(form: FormData, name: string): number {
	const value = text(form, name)?.replaceAll('.', '');
	return value && /^\d+$/.test(value) ? Number(value) : NaN;
}

/** A copy of `ids` with `id` moved `delta` places; unchanged when that leaves the list. */
export function moved(ids: readonly number[], id: number, delta: number): number[] {
	const from = ids.indexOf(id);
	const to = from + delta;
	if (from < 0 || to < 0 || to >= ids.length) return [...ids];
	const rest = ids.filter((other) => other !== id);
	return [...rest.slice(0, to), id, ...rest.slice(to)];
}

/**
 * Uploads the file chosen in `input` and stores its id in the form field `target`, so that a
 * later failure does not ask for the same file again. Returns the failed upload, if any.
 */
export async function attach(
	client: Client,
	form: FormData,
	input: string,
	target: string,
	kind: FileKind
) {
	const chosen = file(form, input);
	if (!chosen) return undefined;
	const result = await upload(client, chosen, kind);
	if (!result.data) return result;
	form.set(target, String(result.data.data.file_id));
	return undefined;
}
