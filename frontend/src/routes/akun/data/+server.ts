import { error } from '@sveltejs/kit';
import { supportExportMyData } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

export const GET: RequestHandler = async (event) => {
	const result = await supportExportMyData({ client: apiClient(event) });
	if (!result.data) {
		const { status, message } = apiError(result);
		error(status, message);
	}
	return new Response(JSON.stringify(result.data.data, null, 2), {
		headers: {
			'Content-Type': 'application/json; charset=utf-8',
			'Content-Disposition': 'attachment; filename="data-forbis.json"',
			'Cache-Control': 'private, no-store'
		}
	});
};
