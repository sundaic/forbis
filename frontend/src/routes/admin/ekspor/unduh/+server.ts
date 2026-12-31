import { error } from '@sveltejs/kit';
import { financeExportData, type FinanceExportDataData } from '#lib/api/index.js';
import { listParams } from '#lib/server/admin-money.js';
import { apiClient } from '#lib/server/api.js';
import { apiError } from '#lib/server/form.js';
import type { RequestHandler } from './$types';

export const GET: RequestHandler = async (event) => {
	const { get, period } = listParams(event.url);
	const result = await financeExportData({
		client: apiClient(event),
		query: {
			dataset: get('dataset') as FinanceExportDataData['query']['dataset'],
			from: period.from,
			to: period.to
		},
		parseAs: 'stream'
	});
	if (!result.response?.ok) {
		const { status, message } = apiError(result);
		error(status, message);
	}
	const headers = new Headers({ 'Cache-Control': 'private, no-store' });
	for (const name of ['content-type', 'content-disposition']) {
		const value = result.response.headers.get(name);
		if (value) headers.set(name, value);
	}
	return new Response(result.response.body, { headers });
};
