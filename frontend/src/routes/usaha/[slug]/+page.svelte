<script lang="ts">
	import { Clock, MapPin, MessageCircle, Truck } from '@lucide/svelte';
	import { page } from '$app/state';
	import Empty from '#lib/components/Empty.svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import Labels from '#lib/components/storefront/Labels.svelte';
	import ProductList from '#lib/components/storefront/ProductList.svelte';
	import StoreLogo from '#lib/components/storefront/StoreLogo.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const store = $derived(data.business);
	const summary = $derived(
		(store.description || `Produk dan jasa dari ${store.name} di Forbis.`).slice(0, 160)
	);
	const facts = $derived(
		[
			{ icon: MapPin, term: 'Kota', value: store.city },
			{ icon: Clock, term: 'Jam buka', value: store.open_hours },
			{ icon: Truck, term: 'Area layanan', value: store.service_area }
		].filter((fact) => fact.value)
	);
</script>

<svelte:head>
	<title>{store.name} — Forbis</title>
	<meta name="description" content={summary} />
	<link rel="canonical" href={data.url} />
	<meta property="og:type" content="website" />
	<meta property="og:title" content={store.name} />
	<meta property="og:description" content={summary} />
	<meta property="og:url" content={data.url} />
	{#if store.logo_url}<meta property="og:image" content={store.logo_url} />{/if}
</svelte:head>

<header
	class="overflow-hidden rounded-2xl border bg-card shadow-lg shadow-primary/5 sm:rounded-3xl"
>
	<div class="panel-brand pattern-stars relative h-20 overflow-hidden sm:h-48">
		<Mascot
			pose="santriwati-wave"
			class="pop-in absolute right-2 -bottom-1 size-24 sm:right-8 sm:-bottom-3 sm:size-52"
		/>
	</div>
	<div class="p-3 sm:p-6">
		<div class="relative -mt-10 flex items-end justify-between gap-3 sm:-mt-20">
			<StoreLogo src={store.logo_url} class="size-14 border-4 border-card sm:size-24" />
			<p
				class={[
					'rounded-full px-3 py-1 text-xs font-bold',
					store.is_open ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
				]}
			>
				{store.is_open ? '● Sedang buka' : '○ Sedang tutup'}
			</p>
		</div>
		<h1 class="mt-1.5 text-lg font-bold sm:mt-3 sm:text-[clamp(1.5rem,1.3rem+1vw,2rem)]">
			{store.name}
		</h1>
		{#if store.category}<p class="text-sm text-muted-foreground">{store.category.name}</p>{/if}
		<div class="mt-1.5 sm:mt-3"><Labels labels={store.labels} /></div>
		{#if store.description}
			<p class="mt-2 max-w-2xl text-sm whitespace-pre-line sm:mt-3 sm:text-base">
				{store.description}
			</p>
		{/if}
		{#if facts.length}
			<dl class="mt-2 flex flex-wrap gap-1.5 text-xs sm:mt-4 sm:gap-2 sm:text-sm">
				{#each facts as fact (fact.term)}
					<div class="flex items-start gap-2 rounded-full bg-secondary/70 px-3 py-1.5">
						<dt>
							<fact.icon class="mt-0.5 size-4 text-primary" aria-hidden="true" />
							<span class="sr-only">{fact.term}</span>
						</dt>
						<dd>{fact.value}</dd>
					</div>
				{/each}
			</dl>
		{/if}
		{#if data.chatUrl}
			<Button
				href={data.chatUrl}
				target="_blank"
				rel="noopener noreferrer"
				class="mt-2 min-h-10 rounded-full px-4 sm:mt-4 sm:min-h-11 sm:px-5"
			>
				<MessageCircle aria-hidden="true" />
				Chat WhatsApp
			</Button>
		{/if}
		{#if !store.orderable}
			<p class="mt-4 rounded-lg bg-warning p-3 text-sm font-semibold text-warning-foreground">
				Toko ini sedang tidak menerima pesanan.
			</p>
		{/if}
	</div>
</header>

<section aria-labelledby="produk-toko" class="mt-4 sm:mt-8">
	<h2 id="produk-toko" class="title-accent mb-3 text-lg font-bold">Produk dan jasa</h2>
	{#if data.products === null}
		<Empty mascot="santri-think" title="Produk belum bisa dimuat" description="Coba lagi sebentar.">
			<Button href={page.url.href} data-sveltekit-reload class="min-h-11">Coba lagi</Button>
		</Empty>
	{:else if data.products.length === 0}
		<Empty
			mascot="santriwati-think"
			title="Belum ada produk"
			description="Toko ini belum menayangkan produk."
		>
			<Button href="/katalog" variant="outline" class="min-h-11">Lihat katalog</Button>
		</Empty>
	{:else}
		<ProductList products={data.products} nextCursor={data.nextCursor} />
	{/if}
</section>
