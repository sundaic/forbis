<script lang="ts">
	import {
		ChevronRight,
		HandHeart,
		MapPin,
		MessageCircle,
		Share2,
		ShieldCheck,
		ShieldAlert
	} from '@lucide/svelte';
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

	const trust = [
		{ icon: ShieldCheck, text: 'Bayar lewat Forbis' },
		{ icon: ShieldAlert, text: 'Ada jalur komplain' },
		{ icon: HandHeart, text: 'Sebagian jadi infaq' }
	];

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
			<div
				class="flex flex-col gap-2 rounded-2xl border bg-card p-3 shadow-lg shadow-primary/5 sm:gap-4 sm:rounded-3xl sm:p-6"
			>
				<h1 class="text-base leading-snug font-bold sm:text-[clamp(1.375rem,1.2rem+1vw,1.875rem)]">
					{product.name}
				</h1>
				<div
					class="panel-brand pattern-stars flex flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2 sm:rounded-2xl sm:px-5 sm:py-4"
				>
					<p class="text-2xl font-extrabold tabular-nums sm:text-4xl">
						{#if product.price_is_from}<span class="mr-1 text-base font-medium">Mulai</span>{/if}
						{formatRupiah(product.price)}
					</p>
					<p
						class={[
							'rounded-full bg-card px-3 py-1 text-xs font-bold',
							product.available ? 'text-primary' : 'text-destructive'
						]}
					>
						{product.available ? '● Tersedia' : '● Habis'}
					</p>
				</div>
				<Labels labels={product.labels} />
				<BuyBox
					orderable={product.orderable}
					available={product.available}
					message={reportState ? undefined : outcome?.message}
					added={outcome?.added}
				/>
				<ul class="grid grid-cols-3 gap-1.5 text-center sm:gap-2">
					{#each trust as item (item.text)}
						<li
							class="flex flex-col items-center gap-1 rounded-xl bg-secondary/60 px-1 py-2 text-[0.7rem] leading-tight font-semibold sm:text-xs"
						>
							<item.icon class="size-4 text-primary sm:size-5" aria-hidden="true" />
							{item.text}
						</li>
					{/each}
				</ul>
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

			<section
				aria-labelledby="toko"
				class="overflow-hidden rounded-2xl border bg-card sm:rounded-3xl"
			>
				<h2 id="toko" class="sr-only">Penjual</h2>
				<div class="panel-brand pattern-stars h-10 sm:h-14"></div>
				<div class="px-4 pb-4 sm:px-6 sm:pb-6">
					<div class="relative -mt-6 flex items-end gap-3">
						<StoreLogo src={store.logo_url} class="size-16 border-4 border-card" />
						<p
							class={[
								'mb-0.5 rounded-full px-3 py-1 text-xs font-bold',
								store.is_open ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
							]}
						>
							{store.is_open ? '● Buka' : '○ Tutup'}
						</p>
					</div>
					<p class="mt-2 truncate text-lg font-bold">{store.name}</p>
					<p class="flex items-center gap-1 text-sm text-muted-foreground">
						<MapPin class="size-3.5 shrink-0" aria-hidden="true" />
						<span class="truncate">{store.city ?? 'Kota belum diisi'}</span>
					</p>
					<div class="mt-3 flex flex-wrap gap-2">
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
				</div>
			</section>

			<section
				aria-labelledby="deskripsi"
				class="rounded-2xl border bg-card p-4 sm:rounded-3xl sm:p-6"
			>
				<h2 id="deskripsi" class="title-accent text-lg font-bold">Deskripsi</h2>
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
		<h2 id="terkait" class="title-accent mb-3 text-lg font-bold">
			Produk lain di {product.category.name}
		</h2>
		<ul class="grid grid-cols-2 gap-3 @lg:grid-cols-3 @3xl:grid-cols-4 @[58rem]:grid-cols-5">
			{#each data.related as other (other.id)}
				<li><ProductCard product={other} /></li>
			{/each}
		</ul>
	</section>
{/if}
