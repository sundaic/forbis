import { error } from '@sveltejs/kit';
import { filesDownload } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

// Private uploads (identity, proofs, attachments). The API decides who may read each one.
export const GET: RequestHandler = async (event) => {
	const id = Number(event.params.id);
	if (!Number.isSafeInteger(id) || id <= 0) error(404, 'Berkas tidak ditemukan');
	const result = await filesDownload({
		client: apiClient(event),
		path: { file_id: id },
		parseAs: 'stream'
	});
	if (!result.response?.ok) {
		const { status, message } = apiError(result);
		error(status, message);
	}
	const headers = new Headers({ 'Cache-Control': 'private, no-store' });
	for (const name of ['content-type', 'content-disposition', 'content-length']) {
		const value = result.response.headers.get(name);
		if (value) headers.set(name, value);
	}
	return new Response(result.response.body, { headers });
};
