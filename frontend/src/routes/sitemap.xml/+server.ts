import { error } from '@sveltejs/kit';
import { catalogListBusinesses, catalogListProducts } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import type { RequestHandler } from './$types';

const STATIC = [
	'/',
	'/katalog',
	'/infaq',
	'/tentang',
	'/cara-belanja',
	'/bantuan',
	'/privasi',
	'/syarat'
];
// shortcut: at most 2000 products and 1000 businesses, split into a sitemap index beyond that.
const MAX_REQUESTS = 40;

export const GET: RequestHandler = async (event) => {
	const client = apiClient(event);
	const paths = [...STATIC];

	let cursor: string | undefined;
	for (let i = 0; i < MAX_REQUESTS; i++) {
		const { data } = await catalogListProducts({ client, query: { limit: 50, cursor } });
		// A partial sitemap would tell search engines the rest is gone.
		if (!data) error(503, 'Peta situs belum bisa dibuat');
		paths.push(...data.data.map((product) => `/produk/${product.slug}`));
		cursor = data.meta.next_cursor ?? undefined;
		if (!cursor) break;
	}
	for (let page = 1; page <= MAX_REQUESTS / 2; page++) {
		const { data } = await catalogListBusinesses({ client, query: { page, per_page: 50 } });
		if (!data) error(503, 'Peta situs belum bisa dibuat');
		paths.push(...data.data.map((business) => `/usaha/${business.slug}`));
		if (page * 50 >= data.meta.total) break;
	}

	// Slugs are [a-z0-9-], so nothing needs XML escaping.
	const urls = paths.map((path) => `<url><loc>${event.url.origin}${path}</loc></url>`).join('');
	return new Response(
		`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}</urlset>`,
		{ headers: { 'Content-Type': 'application/xml', 'Cache-Control': 'public, max-age=3600' } }
	);
};
