<script lang="ts">
	import { Store } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Steps from '#lib/components/buyer/Steps.svelte';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import CartItem from '#lib/components/storefront/CartItem.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const empty = $derived(!data.groups.length && !data.gone.length && !data.failedSlugs.length);
</script>

<div class="mx-auto max-w-3xl">
	<PageHeader
		title="Keranjang"
		description={empty ? undefined : 'Setiap toko dipesan terpisah.'}
		noindex
	/>
	{#if !empty}<Steps current={0} />{/if}
	<FormMessage message={form?.message} />

	{#if data.gone.length}
		<div class="mb-4 rounded-2xl border bg-warning p-4 text-warning-foreground">
			<p class="font-semibold">{data.gone.length} produk sudah tidak tayang.</p>
			<form method="POST" action="?/hapus" {@attach enhance(busy)} class="mt-2">
				{#each data.gone as slug (slug)}<input type="hidden" name="slug" value={slug} />{/each}
				<Button type="submit" variant="outline" class="min-h-11 rounded-full bg-card">
					Hapus dari keranjang
				</Button>
			</form>
		</div>
	{/if}
	{#if data.failedSlugs.length}
		<div class="mb-4 rounded-2xl border bg-card p-4">
			<p class="text-sm font-semibold">
				{data.failedSlugs.length} produk belum bisa dimuat. Isinya tetap tersimpan.
			</p>
			<Button href="/keranjang" variant="outline" data-sveltekit-reload class="mt-2 min-h-11">
				Coba lagi
			</Button>
		</div>
	{/if}

	{#if empty}
		<Empty
			mascot="santriwati-wave"
			title="Keranjangmu masih kosong"
			description="Yuk, lihat produk dan jasa dari usaha alumni."
		>
			<Button href="/katalog" class="min-h-11 rounded-full px-6">Mulai belanja</Button>
		</Empty>
	{/if}

	<div class="flex flex-col gap-3 sm:gap-5">
		{#each data.groups as group (group.business.slug)}
			<section
				aria-label="Toko {group.business.name}"
				class="rise rounded-2xl border bg-card shadow-sm sm:rounded-3xl"
			>
				<h2 class="border-b px-3 py-1 font-bold sm:px-5 sm:py-2">
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
					<a href="/usaha/{group.business.slug}" class="flex min-h-11 items-center gap-2">
						<span class="rounded-full bg-primary/10 p-2 text-primary" aria-hidden="true">
							<Store class="size-4" />
						</span>
						{group.business.name}
					</a>
				</h2>
				<ul class="space-y-2 p-2 sm:space-y-3 sm:p-4">
					{#each group.items as item (item.slug)}
						<li
							class="rounded-2xl bg-background p-2 sm:p-3 max-sm:[&_:is(a,button,input)]:scroll-mb-24"
						>
							<CartItem {item} />
						</li>
					{/each}
				</ul>
				<!-- Stays above the bottom bar on phones while this shop's items are on screen. -->
				<div
					class="flex flex-wrap items-center justify-between gap-2 rounded-b-2xl border-t bg-card px-3 py-2 max-sm:sticky max-sm:bottom-[calc(3.5rem+env(safe-area-inset-bottom))] max-sm:z-10 sm:gap-3 sm:rounded-b-3xl sm:px-5 sm:py-4"
				>
					<div>
						<p class="text-xs text-muted-foreground sm:text-sm">Subtotal (belum termasuk ongkir)</p>
						<p class="text-lg font-extrabold text-primary tabular-nums sm:text-2xl">
							{formatRupiah(group.subtotal)}
						</p>
					</div>
					{#if group.blocked}
						<p class="text-sm font-semibold text-destructive">
							Hapus produk yang tidak bisa dipesan untuk lanjut.
						</p>
					{:else}
						<Button
							href="/checkout?usaha={group.business.slug}"
							class="min-h-11 rounded-full px-6 font-bold sm:min-h-12 sm:px-8"
						>
							Checkout
						</Button>
					{/if}
				</div>
			</section>
		{/each}
	</div>
</div>
