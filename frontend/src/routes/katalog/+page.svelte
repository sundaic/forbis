<script lang="ts">
	import { LayoutGrid, SlidersHorizontal, X } from '@lucide/svelte';
	import { page } from '$app/state';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import FilterForm from '#lib/components/storefront/FilterForm.svelte';
	import type { Pose } from '#lib/mascot/poses.js';
	import ProductList from '#lib/components/storefront/ProductList.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const chip =
		'flex min-h-11 items-center gap-1.5 rounded-full border px-4 text-sm font-medium transition active:scale-95';

	const artwork = ['makanan', 'fashion', 'jasa', 'pendidikan', 'lainnya'];
	const hosts: Record<string, Pose> = {
		makanan: 'koki-wave',
		fashion: 'penjahit-wave',
		jasa: 'desainer-point',
		pendidikan: 'guru-read',
		lainnya: 'pengrajin-cheer'
	};
	const emptyHost = $derived<Pose>(
		hosts[data.filters.category ?? ''] ?? (data.chips.length ? 'santri-think' : 'santriwati-wave')
	);
	const tiles = $derived(
		[
			{ value: undefined, label: 'Semua' },
			...(data.categories as { value: string; label: string }[])
		].map((tile) => ({ ...tile, active: data.filters.category === tile.value }))
	);

	/** The current search with another category, back on the first page. */
	function categoryHref(slug?: string): string {
		const url = new URL(page.url.href);
		url.searchParams.delete('cursor');
		if (slug) url.searchParams.set('category', slug);
		else url.searchParams.delete('category');
		return url.pathname + url.search;
	}
</script>

<svelte:head>
	<meta
		name="description"
		content="Belanja produk dan jasa dari usaha alumni pesantren di Forbis."
	/>
	<link rel="canonical" href="{page.url.origin}/katalog" />
</svelte:head>

<PageHeader
	title="Katalog"
	description="Produk dan jasa dari usaha alumni pesantren."
	mascot="santriwati-point"
/>

{#if data.categories.length}
	<nav aria-label="Kategori" class="mb-2 sm:mb-5">
		<ul class="flex [scrollbar-width:none] gap-2 overflow-x-auto p-1 sm:justify-center sm:gap-5">
			{#each tiles as tile (tile.label)}
				<li class="shrink-0">
					<!-- eslint-disable svelte/no-navigation-without-resolve -->
					<a
						href={categoryHref(tile.value)}
						aria-current={tile.active ? 'true' : undefined}
						class={[
							'group flex w-16 flex-col items-center gap-1 text-center text-[0.7rem] leading-tight sm:w-24 sm:gap-2 sm:text-sm',
							tile.active ? 'font-extrabold text-primary' : 'font-semibold'
						]}
					>
						{#if tile.value}
							<img
								src={`/img/category-${artwork.includes(tile.value) ? tile.value : 'lainnya'}.webp`}
								alt=""
								width="400"
								height="400"
								class={[
									'size-12 rounded-full border-2 object-cover shadow-md transition duration-300 group-hover:scale-105 sm:size-20 sm:border-4',
									tile.active ? 'border-primary ring-2 ring-primary/30' : 'border-card'
								]}
							/>
						{:else}
							<span
								class={[
									'flex size-12 items-center justify-center rounded-full border-2 bg-primary/10 text-primary shadow-md sm:size-20 sm:border-4',
									tile.active ? 'border-primary ring-2 ring-primary/30' : 'border-card'
								]}
								aria-hidden="true"
							>
								<LayoutGrid class="size-5 sm:size-8" />
							</span>
						{/if}
						{tile.label}
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				</li>
			{/each}
		</ul>
	</nav>
{/if}

<div class="lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] lg:items-start lg:gap-6">
	<aside aria-label="Filter">
		<div
			class="hidden overflow-hidden rounded-3xl border border-t-4 border-t-primary bg-card p-4 shadow-sm lg:block"
		>
			<h2 class="mb-3 flex items-center gap-2 font-bold">
				<span class="rounded-full bg-primary/10 p-2 text-primary" aria-hidden="true">
					<SlidersHorizontal class="size-4" />
				</span>
				Filter
			</h2>
			{#key page.url.search}
				<FilterForm
					prefix="panel"
					filters={data.filters}
					categories={data.categories}
					kinds={data.kinds}
				/>
			{/key}
		</div>
		<!-- Keyed: the sheet folds back after a filter is applied. -->
		{#key page.url.search}
			<details class="mb-2 rounded-2xl border bg-card shadow-sm lg:hidden">
				<summary class="flex min-h-10 cursor-pointer items-center gap-2 px-3 text-sm font-semibold">
					<SlidersHorizontal class="size-4" aria-hidden="true" />
					Filter{data.chips.length ? ` (${data.chips.length})` : ''}
				</summary>
				<div class="border-t p-4">
					<FilterForm
						prefix="sheet"
						filters={data.filters}
						categories={data.categories}
						kinds={data.kinds}
					/>
				</div>
			</details>
		{/key}
	</aside>

	<section aria-labelledby="hasil" class="min-w-0">
		<h2 id="hasil" class="sr-only">Daftar produk</h2>
		<nav aria-label="Urutkan">
			<ul class="flex flex-wrap gap-1.5 sm:gap-2">
				{#each data.sorts as sort (sort.label)}
					<li>
						<!-- eslint-disable svelte/no-navigation-without-resolve -->
						<a
							href={sort.href}
							aria-current={sort.active ? 'true' : undefined}
							class={[
								chip,
								sort.active ? 'flat border-primary bg-primary text-primary-foreground' : 'bg-card'
							]}
						>
							{sort.label}
						</a>
						<!-- eslint-enable svelte/no-navigation-without-resolve -->
					</li>
				{/each}
			</ul>
		</nav>

		{#if data.chips.length}
			<ul class="mt-3 flex flex-wrap items-center gap-2" aria-label="Filter aktif">
				{#each data.chips as item (item.href)}
					<li>
						<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
						<a href={item.href} class={[chip, 'border-primary/30 bg-primary/10 text-primary']}>
							<span class="sr-only">Hapus filter </span>
							<span class="max-w-48 truncate">{item.label}</span>
							<X class="size-4" aria-hidden="true" />
						</a>
					</li>
				{/each}
				<li>
					<Button variant="link" href={data.resetHref} class="min-h-11">Hapus semua</Button>
				</li>
			</ul>
		{/if}

		<div class="mt-2 sm:mt-4">
			{#if data.products === null}
				<Empty
					mascot="santri-think"
					title="Katalog belum bisa dimuat"
					description="Periksa koneksi, lalu coba lagi."
				>
					<Button href={page.url.href} data-sveltekit-reload class="min-h-11">Coba lagi</Button>
					<Button href="/katalog" variant="outline" class="min-h-11">Buka katalog awal</Button>
				</Empty>
			{:else if data.products.length === 0}
				<Empty
					mascot={emptyHost}
					title={data.chips.length ? 'Tidak ada yang cocok' : 'Belum ada produk'}
					description={data.chips.length
						? 'Coba kata lain atau kurangi filternya.'
						: 'Produk dari mitra akan tampil di sini.'}
				>
					{#if data.chips.length}
						<Button href={data.resetHref} class="min-h-11">Hapus filter</Button>
					{/if}
				</Empty>
			{:else}
				<ProductList products={data.products} nextCursor={data.nextCursor} />
			{/if}
		</div>
	</section>
</div>
