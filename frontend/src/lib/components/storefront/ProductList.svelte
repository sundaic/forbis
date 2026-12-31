<!-- Product grid with cursor paging: "Muat lagi" appends with JS and is a plain link without it. -->
<script lang="ts">
	import { preloadData } from '$app/navigation';
	import { page } from '$app/state';
	import type { ProductCard as Product } from '#lib/api/index.js';
	import ProductCard from '#lib/components/ProductCard.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let { products, nextCursor }: { products: Product[]; nextCursor: string | null } = $props();

	// Both reset whenever the server sends a new first page (other filters, other store).
	let list = $derived(products);
	let next = $derived(nextCursor);
	let loading = $state(false);

	const withCursor = (cursor: string | null) => {
		const url = new URL(page.url.href);
		if (cursor) url.searchParams.set('cursor', cursor);
		else url.searchParams.delete('cursor');
		return url.pathname + url.search;
	};

	async function more(event: MouseEvent) {
		if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || !next) return;
		event.preventDefault();
		if (loading) return;
		loading = true;
		const href = withCursor(next);
		const source = products;
		const result = await preloadData(href).catch(() => null);
		loading = false;
		if (source !== products) return;
		if (result?.type !== 'loaded' || !result.data.products) {
			location.assign(href);
			return;
		}
		list = [...list, ...(result.data.products as Product[])];
		next = result.data.nextCursor as string | null;
	}
</script>

<div class="@container">
	<ul class="grid grid-cols-2 gap-3 @lg:grid-cols-3 @3xl:grid-cols-4 @[58rem]:grid-cols-5">
		{#each list as product (product.id)}
			<li><ProductCard {product} /></li>
		{/each}
	</ul>
</div>
<div class="mt-6 flex flex-wrap justify-center gap-3">
	{#if page.url.searchParams.has('cursor')}
		<Button variant="ghost" href={withCursor(null)} class="min-h-11 rounded-full px-5">
			Kembali ke awal
		</Button>
	{/if}
	{#if next}
		<Button
			variant="outline"
			href={withCursor(next)}
			onclick={more}
			aria-busy={loading}
			class="min-h-11 rounded-full bg-card px-8"
		>
			{loading ? 'Memuat…' : 'Muat lagi'}
		</Button>
	{/if}
</div>
<p class="sr-only" aria-live="polite">{list.length} produk ditampilkan</p>
