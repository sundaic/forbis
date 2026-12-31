import { error } from '@sveltejs/kit';
import { adminGetIdentityFile } from '#lib/api/index.js';
import { routeId } from '#lib/server/admin.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

// KTP and selfie: the API checks the role and records every view.
export const GET: RequestHandler = async (event) => {
	const { kind } = event.params;
	if (kind !== 'ktp' && kind !== 'selfie') error(404, 'Berkas tidak ditemukan');
	const result = await adminGetIdentityFile({
		client: apiClient(event),
		path: { business_id: routeId(event.params.id), kind },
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
	return new Response(result.response.body as ReadableStream, { headers });
};
