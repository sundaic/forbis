import { authLegalGet } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { parseMarkdown } from '#lib/server/storefront.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const terms = await authLegalGet({ client: apiClient(event), path: { name: 'terms' } });
	// The official contacts live in the complaints section of the terms.
	const blocks = parseMarkdown(terms.data?.data.content ?? '');
	const start = blocks.findIndex((b) => b.type === 'heading' && b.text.endsWith('Pengaduan'));
	const end = blocks.findIndex((b, i) => i > start && b.type === 'heading');
	return {
		contacts: start < 0 ? [] : blocks.slice(start + 1, end < 0 ? undefined : end)
	};
};
