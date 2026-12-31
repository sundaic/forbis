<script lang="ts">
	import { BadgeCheck, ImageOff, MapPin } from '@lucide/svelte';
	import type { ProductCard } from '#lib/api/index.js';
	import { formatRupiah } from '#lib/format.js';

	let { product }: { product: ProductCard } = $props();

	const verified = $derived(product.labels.includes('Alumni Terverifikasi'));
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- route contract: docs/frontend.md -->

<!-- The whole card is one link, so there is one tap target and one tab stop. -->
<a
	href={`/produk/${product.slug}`}
	class="lift group flex h-full flex-col overflow-hidden rounded-2xl border bg-card sm:rounded-3xl"
	onclick={(event) => {
		// The clicked photo grows into the one on the product page. Not for new-tab clicks, and only
		// one element may carry the name or the browser drops the transition.
		if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
		for (const named of document.querySelectorAll<HTMLElement>('img[style*="foto-produk"]'))
			named.style.viewTransitionName = '';
		const photo = event.currentTarget.querySelector('img');
		if (photo) photo.style.viewTransitionName = 'foto-produk';
	}}
>
	<div class="relative aspect-square overflow-hidden bg-muted">
		{#if product.image_url}
			<img
				src={product.image_url}
				alt=""
				width="400"
				height="400"
				loading="lazy"
				class="size-full object-cover transition duration-300 group-hover:scale-105"
			/>
		{:else}
			<div class="flex size-full items-center justify-center text-muted-foreground">
				<ImageOff class="size-8" aria-hidden="true" />
			</div>
		{/if}
		{#if !product.available}
			<span
				class="absolute inset-x-0 bottom-0 bg-foreground/75 py-1 text-center text-xs font-bold text-background"
			>
				Habis
			</span>
		{:else if product.labels.includes('Halal')}
			<span
				class="absolute top-2 left-2 rounded-full bg-card/95 px-2 py-0.5 text-[0.7rem] font-bold text-primary"
			>
				Halal
			</span>
		{/if}
	</div>
	<div class="flex flex-1 flex-col gap-0.5 p-2 sm:gap-1 sm:p-3">
		<h3 class="line-clamp-2 text-xs leading-snug font-medium sm:text-sm">{product.name}</h3>
		<p class="text-sm font-bold text-primary tabular-nums sm:text-base">
			{#if product.price_is_from}<span class="mr-1 text-xs font-medium">
					Mulai
				</span>{/if}{formatRupiah(product.price)}
		</p>
		<p
			class="mt-auto flex items-center gap-1 text-[0.7rem] text-muted-foreground sm:pt-1 sm:text-xs"
		>
			{#if verified}
				<BadgeCheck class="size-3.5 shrink-0 text-primary" aria-hidden="true" />
				<span class="sr-only">Alumni terverifikasi:</span>
			{/if}
			<span class="truncate">{product.business.name}</span>
		</p>
		{#if product.business.city}
			<p class="hidden items-center gap-1 text-xs text-muted-foreground sm:flex">
				<MapPin class="size-3.5 shrink-0" aria-hidden="true" />
				<span class="truncate">{product.business.city}</span>
			</p>
		{/if}
	</div>
</a>
