import { authLegalGet } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { unwrap } from '#lib/server/form.js';
import { parseMarkdown } from '#lib/server/storefront.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const { version, content } = unwrap(
		await authLegalGet({ client: apiClient(event), path: { name: 'privacy' } })
	).data;
	return { version, blocks: parseMarkdown(content) };
};
