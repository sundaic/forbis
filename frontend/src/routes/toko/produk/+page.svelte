<script lang="ts">
	import type { PageProps } from './$types';
	import { Copy, ImageOff, Package, Pencil, Plus, Search } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import Confirm from '#lib/components/toko/Confirm.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	// A suspended business can look, not change.
	const writable = $derived(data.status === 'aktif');
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader title="Produk" description={`${data.meta.total} produk`} noindex>
	{#snippet actions()}
		{#if writable}
			<Button href="/toko/produk/baru">
				<Plus class="size-4" aria-hidden="true" />Tambah produk
			</Button>
		{/if}
	{/snippet}
</PageHeader>

<form method="GET" role="search" class="mb-4 flex flex-wrap gap-2">
	<label class="min-w-48 flex-1">
		<span class="sr-only">Cari produk</span>
		<input
			type="search"
			name="q"
			value={data.q}
			maxlength="100"
			placeholder="Cari nama produk"
			class="w-full rounded-lg border border-input bg-card px-3 py-2"
		/>
	</label>
	<label>
		<span class="sr-only">Status</span>
		<select name="status" class="rounded-lg border border-input bg-card px-3 py-2">
			<option value="">Semua status</option>
			{#each [['aktif', 'Aktif'], ['draf', 'Draf'], ['nonaktif', 'Nonaktif']] as [value, label] (value)}
				<option {value} selected={data.filter === value}>{label}</option>
			{/each}
		</select>
	</label>
	<Button type="submit" variant="outline"><Search class="size-4" aria-hidden="true" />Cari</Button>
</form>

<div class="mb-3 flex flex-col gap-2">
	<FormMessage message={form && 'message' in form ? form.message : null} />
	<FormMessage success message={form && 'success' in form ? form.success : null} />
</div>

{#if data.products.length}
	<ul class="flex flex-col gap-3">
		{#each data.products as product (product.id)}
			<li class="rounded-2xl border bg-card p-4">
				<div class="flex gap-3">
					{#if product.images?.[0]?.url}
						<img
							src={product.images[0].url}
							alt=""
							width="80"
							height="80"
							loading="lazy"
							class="size-20 shrink-0 rounded-xl object-cover"
						/>
					{:else}
						<span
							class="flex size-20 shrink-0 items-center justify-center rounded-xl bg-muted text-muted-foreground"
						>
							<ImageOff class="size-6" aria-label="Belum ada foto" />
						</span>
					{/if}
					<div class="min-w-0 flex-1">
						<h2 class="line-clamp-2 font-semibold">{product.name}</h2>
						<p class="font-bold text-primary tabular-nums">
							{product.price_is_from ? 'Mulai ' : ''}{formatRupiah(product.price)}
						</p>
						<div class="mt-1 flex flex-wrap items-center gap-2 text-xs">
							<StatusBadge kind="product" value={product.status} />
							{#if !product.available}<span class="font-bold text-destructive">Habis</span>{/if}
						</div>
						{#if product.taken_down_at}
							<p class="mt-1 text-xs text-destructive">
								Diturunkan admin: {product.taken_down_reason}
							</p>
						{/if}
					</div>
				</div>
				{#if writable}
					<div class="mt-3 flex flex-wrap items-start gap-2">
						<Button variant="outline" href={`/toko/produk/${product.id}`}>
							<Pencil class="size-4" aria-hidden="true" />Ubah
						</Button>
						<form method="POST" action="?/availability" {@attach enhance(busy)}>
							<input type="hidden" name="id" value={product.id} />
							<input type="hidden" name="available" value={String(!product.available)} />
							<Button type="submit" variant="outline">
								{product.available ? 'Tandai habis' : 'Tandai tersedia'}
							</Button>
						</form>
						<form method="POST" action="?/duplicate" {@attach enhance(busy)}>
							<input type="hidden" name="id" value={product.id} />
							<Button type="submit" variant="ghost">
								<Copy class="size-4" aria-hidden="true" />Duplikat
							</Button>
						</form>
						<Confirm label="Hapus" warning={`Hapus "${product.name}"? Tidak bisa dibatalkan.`}>
							<form method="POST" action="?/delete" {@attach enhance(busy)}>
								<input type="hidden" name="id" value={product.id} />
								<Button type="submit" variant="destructive">Ya, hapus produk</Button>
							</form>
						</Confirm>
					</div>
				{/if}
			</li>
		{/each}
	</ul>
	<Pagination meta={data.meta} />
{:else if data.q || data.filter}
	<Empty
		title="Tidak ada produk yang cocok"
		description="Coba kata kunci atau status lain."
		icon={Search}
	>
		<Button variant="outline" href="/toko/produk">Hapus filter</Button>
	</Empty>
{:else if data.meta.total}
	<Empty title="Halaman ini kosong" icon={Search}>
		<Button variant="outline" href="/toko/produk">Ke halaman pertama</Button>
	</Empty>
{:else}
	<Empty
		title="Belum ada produk"
		description="Tambahkan produk atau jasa pertamamu."
		icon={Package}
	>
		{#if writable}<Button href="/toko/produk/baru">Tambah produk</Button>{/if}
	</Empty>
{/if}
