<script lang="ts">
	import { ChevronRight, MapPin, MessageCircle, Share2 } from '@lucide/svelte';
	import { page } from '$app/state';
	import ProductCard from '#lib/components/ProductCard.svelte';
	import BuyBox from '#lib/components/storefront/BuyBox.svelte';
	import Gallery from '#lib/components/storefront/Gallery.svelte';
	import Labels from '#lib/components/storefront/Labels.svelte';
	import ReportForm from '#lib/components/storefront/ReportForm.svelte';
	import StoreLogo from '#lib/components/storefront/StoreLogo.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import type { FormState } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	type Outcome = FormState & { added?: boolean; reported?: boolean };

	const product = $derived(data.product);
	const store = $derived(product.business);
	const outcome = $derived(form as Outcome | null);
	const reportState = $derived(outcome?.values && 'reason' in outcome.values ? outcome : null);
	const summary = $derived(
		(product.description || `${product.name} dari ${store.name} di Forbis.`).slice(0, 160)
	);
	const facts = $derived(
		[
			['Jenis', product.kind === 'jasa' ? 'Jasa' : 'Barang'],
			['Kategori', product.category.name],
			['Asal', product.origin],
			['No. registrasi', product.registration_no]
		].filter((fact) => fact[1])
	);
</script>

<svelte:head>
	<title>{product.name} — Forbis</title>
	<meta name="description" content={summary} />
	<link rel="canonical" href={data.url} />
	<meta property="og:type" content="product" />
	<meta property="og:site_name" content="Forbis" />
	<meta property="og:title" content={product.name} />
	<meta property="og:description" content={summary} />
	<meta property="og:url" content={data.url} />
	{#if data.images[0]}
		<meta property="og:image" content={data.images[0]} />
		<meta name="twitter:card" content="summary_large_image" />
	{/if}
	<!-- Data block, not a script; the server escapes every "<" in it. -->
	<!-- eslint-disable-next-line svelte/no-at-html-tags -->
	{@html `<script type="application/ld+json">${data.jsonLd}</` + 'script>'}
</svelte:head>

<nav aria-label="Jejak halaman" class="mb-1 text-xs text-muted-foreground sm:mb-4 sm:text-sm">
	<ol class="flex flex-wrap items-center gap-1">
		<li><Button variant="link" href="/katalog" class="min-h-11 px-0">Katalog</Button></li>
		<li aria-hidden="true"><ChevronRight class="size-4" /></li>
		<li>
			<Button variant="link" href="/katalog?category={product.category.slug}" class="min-h-11 px-0">
				{product.category.name}
			</Button>
		</li>
	</ol>
</nav>

<div class="grid grid-cols-1 gap-2 sm:gap-6 lg:grid-cols-2 lg:items-start">
	{#key product.id}
		<div class="min-w-0 lg:sticky lg:top-24">
			<Gallery images={data.images} name={product.name} />
		</div>

		<div class="flex min-w-0 flex-col gap-2 sm:gap-4">
			<div class="flex flex-col gap-1.5 rounded-2xl border bg-card p-3 sm:gap-3 sm:p-6">
				<h1 class="text-base leading-snug font-bold sm:text-[clamp(1.375rem,1.2rem+1vw,1.875rem)]">
					{product.name}
				</h1>
				<p class="text-xl font-bold text-primary tabular-nums sm:text-3xl">
					{#if product.price_is_from}<span class="mr-1 text-base font-medium">Mulai</span>{/if}
					{formatRupiah(product.price)}
				</p>
				<Labels labels={product.labels} />
				<p class="text-sm font-semibold">
					{#if product.available}
						<span class="text-primary">● Tersedia</span>
					{:else}
						<span class="text-destructive">● Habis</span>
					{/if}
				</p>
				<BuyBox
					orderable={product.orderable}
					available={product.available}
					message={reportState ? undefined : outcome?.message}
					added={outcome?.added}
				/>
				<Button
					variant="ghost"
					href={data.shareUrl}
					target="_blank"
					rel="noopener noreferrer"
					class="min-h-11 self-start rounded-full"
				>
					<Share2 aria-hidden="true" />
					Bagikan ke WhatsApp
				</Button>
			</div>

			<section aria-labelledby="toko" class="rounded-2xl border bg-card p-4 sm:p-6">
				<h2 id="toko" class="sr-only">Penjual</h2>
				<div class="flex items-center gap-3">
					<StoreLogo src={store.logo_url} class="size-14" />
					<div class="min-w-0 flex-1">
						<p class="truncate font-bold">{store.name}</p>
						<p class="flex items-center gap-1 text-sm text-muted-foreground">
							<MapPin class="size-3.5 shrink-0" aria-hidden="true" />
							<span class="truncate">{store.city ?? 'Kota belum diisi'}</span>
							<span>· {store.is_open ? 'Buka' : 'Tutup'}</span>
						</p>
					</div>
				</div>
				<div class="mt-4 flex flex-wrap gap-2">
					<Button href="/usaha/{store.slug}" variant="outline" class="min-h-11 rounded-full px-5">
						Lihat toko
					</Button>
					{#if data.chatUrl}
						<Button
							href={data.chatUrl}
							variant="outline"
							target="_blank"
							rel="noopener noreferrer"
							class="min-h-11 rounded-full px-5"
						>
							<MessageCircle aria-hidden="true" />
							WhatsApp
						</Button>
					{/if}
				</div>
			</section>

			<section aria-labelledby="deskripsi" class="rounded-2xl border bg-card p-4 sm:p-6">
				<h2 id="deskripsi" class="text-lg font-bold">Deskripsi</h2>
				<p class="mt-2 leading-relaxed whitespace-pre-line">
					{product.description || 'Penjual belum menulis deskripsi.'}
				</p>
				<dl class="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 border-t pt-4 text-sm">
					{#each facts as [term, value] (term)}
						<dt class="text-muted-foreground">{term}</dt>
						<dd class="font-medium break-words">{value}</dd>
					{/each}
				</dl>
			</section>

			<ReportForm
				signedIn={data.signedIn}
				loginHref="/masuk?next={encodeURIComponent(page.url.pathname)}"
				state={reportState}
				reported={outcome?.reported ?? false}
			/>
		</div>
	{/key}
</div>

{#if data.related.length}
	<section aria-labelledby="terkait" class="@container mt-10">
		<h2 id="terkait" class="mb-3 text-lg font-bold">Produk lain di {product.category.name}</h2>
		<ul class="grid grid-cols-2 gap-3 @lg:grid-cols-3 @3xl:grid-cols-4 @[58rem]:grid-cols-5">
			{#each data.related as other (other.id)}
				<li><ProductCard product={other} /></li>
			{/each}
		</ul>
	</section>
{/if}
