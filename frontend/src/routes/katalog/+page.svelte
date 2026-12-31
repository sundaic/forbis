<script lang="ts">
	import { PackageSearch, SlidersHorizontal, TriangleAlert, X } from '@lucide/svelte';
	import { page } from '$app/state';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import FilterForm from '#lib/components/storefront/FilterForm.svelte';
	import ProductList from '#lib/components/storefront/ProductList.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const chip = 'flex min-h-11 items-center gap-1.5 rounded-full border px-4 text-sm font-medium';
</script>

<svelte:head>
	<meta
		name="description"
		content="Belanja produk dan jasa dari usaha alumni pesantren di Forbis."
	/>
	<link rel="canonical" href="{page.url.origin}/katalog" />
</svelte:head>

<PageHeader title="Katalog" description="Produk dan jasa dari usaha alumni pesantren." />

<div class="lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] lg:items-start lg:gap-6">
	<aside aria-label="Filter">
		<div class="hidden rounded-2xl border bg-card p-4 lg:block">
			<h2 class="mb-3 font-bold">Filter</h2>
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
			<details class="mb-2 rounded-xl border bg-card lg:hidden">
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
								sort.active ? 'border-primary bg-primary text-primary-foreground' : 'bg-card'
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
					icon={TriangleAlert}
					title="Katalog belum bisa dimuat"
					description="Periksa koneksi, lalu coba lagi."
				>
					<Button href={page.url.href} data-sveltekit-reload class="min-h-11">Coba lagi</Button>
					<Button href="/katalog" variant="outline" class="min-h-11">Buka katalog awal</Button>
				</Empty>
			{:else if data.products.length === 0}
				<Empty
					icon={PackageSearch}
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
