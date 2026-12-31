<script lang="ts">
	import { ShoppingCart, Store } from '@lucide/svelte';
	import { enhance } from '$app/forms';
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
			icon={ShoppingCart}
			title="Keranjangmu masih kosong"
			description="Yuk, lihat produk dan jasa dari usaha alumni."
		>
			<Button href="/katalog" class="min-h-11 rounded-full px-6">Mulai belanja</Button>
		</Empty>
	{/if}

	<div class="flex flex-col gap-4">
		{#each data.groups as group (group.business.slug)}
			<section
				aria-label="Toko {group.business.name}"
				class="rounded-2xl border bg-card p-4 sm:p-6"
			>
				<h2 class="border-b pb-3 font-bold">
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
					<a href="/usaha/{group.business.slug}" class="flex min-h-11 items-center gap-2">
						<Store class="size-5 text-primary" aria-hidden="true" />
						{group.business.name}
					</a>
				</h2>
				<ul class="divide-y">
					{#each group.items as item (item.slug)}
						<li class="py-4"><CartItem {item} /></li>
					{/each}
				</ul>
				<div class="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
					<div>
						<p class="text-sm text-muted-foreground">Subtotal (belum termasuk ongkir)</p>
						<p class="text-xl font-bold tabular-nums">{formatRupiah(group.subtotal)}</p>
					</div>
					{#if group.blocked}
						<p class="text-sm font-semibold text-destructive">
							Hapus produk yang tidak bisa dipesan untuk lanjut.
						</p>
					{:else}
						<Button
							href="/checkout?usaha={group.business.slug}"
							class="min-h-12 w-full rounded-full px-8 sm:w-auto"
						>
							Checkout
						</Button>
					{/if}
				</div>
			</section>
		{/each}
	</div>
</div>
