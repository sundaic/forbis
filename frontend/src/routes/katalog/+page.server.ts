import { redirect } from '@sveltejs/kit';
import { catalogListCategories, catalogListProducts } from '#lib/api/index.js';
import { apiClient } from '#lib/server/api.js';
import { catalogFilters, catalogHref, KINDS, SORTS } from '#lib/server/storefront.js';
import { formatRupiah } from '#lib/format.js';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async (event) => {
	const params = event.url.searchParams;
	const filters = catalogFilters(params);
	// A GET form sends every field; keep shared links short.
	if ([...params.values()].includes('')) {
		const cursor = params.get('cursor');
		const href = catalogHref(filters);
		redirect(
			303,
			cursor ? `${href}${href.includes('?') ? '&' : '?'}cursor=${encodeURIComponent(cursor)}` : href
		);
	}

	const client = apiClient(event);
	const cursor = params.get('cursor') || undefined;
	const [categories, products] = await Promise.all([
		catalogListCategories({ client }),
		catalogListProducts({
			client,
			query: { ...filters, cursor, limit: 20 }
		})
	]);
	// A hand-edited cursor is not a broken catalog: start again from the first page.
	if (cursor && products.response?.status === 422) redirect(303, catalogHref(filters));
	const options = (categories.data?.data ?? []).map((c) => ({ value: c.slug, label: c.name }));

	const labels: Record<keyof typeof filters, () => string> = {
		q: () => `“${filters.q}”`,
		category: () =>
			options.find((o) => o.value === filters.category)?.label ?? String(filters.category),
		city: () => `Kota ${filters.city}`,
		kind: () => KINDS.find((k) => k.value === filters.kind)!.label,
		min_price: () => `Mulai ${formatRupiah(filters.min_price!)}`,
		max_price: () => `Maks. ${formatRupiah(filters.max_price!)}`,
		sort: () => ''
	};
	const chips = (Object.keys(filters) as (keyof typeof filters)[])
		.filter((name) => name !== 'sort')
		.map((name) => ({
			label: labels[name](),
			href: catalogHref({ ...filters, [name]: undefined })
		}));

	return {
		filters,
		chips,
		categories: options,
		kinds: KINDS,
		sorts: SORTS.map((sort) => ({
			label: sort.label,
			active: sort.value === (filters.sort ?? 'terbaru'),
			href: catalogHref({
				...filters,
				sort: sort.value === 'terbaru' ? undefined : sort.value
			})
		})),
		resetHref: catalogHref({ sort: filters.sort }),
		// null: the catalog could not be loaded, which is not the same as an empty one.
		products: products.data?.data ?? null,
		nextCursor: products.data?.meta.next_cursor ?? null
	};
};
