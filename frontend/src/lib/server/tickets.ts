import type { Client } from '#lib/api/client/index.js';
import { file, upload } from './form.js';

/** Uploads the optional attachment; `failure` is the API result when that did not work. */
export async function attachment(client: Client, form: FormData) {
	const chosen = file(form, 'berkas');
	if (!chosen) return { fileId: undefined, failure: undefined };
	const result = await upload(client, chosen, 'lampiran');
	if (result.error || !result.data) return { fileId: undefined, failure: result };
	return { fileId: result.data.data.file_id, failure: undefined };
}
