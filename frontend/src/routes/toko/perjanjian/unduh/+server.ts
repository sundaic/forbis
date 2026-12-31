import { error } from '@sveltejs/kit';
import { mitraGetAgreementFile } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

export const GET: RequestHandler = async (event) => {
	const result = await mitraGetAgreementFile({ client: apiClient(event), parseAs: 'stream' });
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
