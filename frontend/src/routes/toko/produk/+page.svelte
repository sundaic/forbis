<script lang="ts">
	import type { PageProps } from './$types';
	import { Copy, ImageOff, Pencil, Plus, Search } from '@lucide/svelte';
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

<PageHeader
	title="Produk"
	description={`${data.meta.total} produk`}
	mascot="santriwati-point"
	noindex
>
	{#snippet actions()}
		{#if writable}
			<Button href="/toko/produk/baru" class="bg-card text-primary hover:bg-card/90">
				<Plus class="size-4" aria-hidden="true" />Tambah produk
			</Button>
		{/if}
	{/snippet}
</PageHeader>

<form
	method="GET"
	role="search"
	class="mb-4 grid grid-cols-[1fr_auto] gap-2 rounded-2xl border bg-card p-2 shadow-sm shadow-primary/5 sm:flex"
>
	<label class="col-span-2 min-w-0 sm:flex-1">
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
		<select name="status" class="w-full rounded-lg border border-input bg-card px-3 py-2">
			<option value="">Semua status</option>
			{#each [['aktif', 'Aktif'], ['draf', 'Draf'], ['nonaktif', 'Nonaktif']] as [value, label] (value)}
				<option {value} selected={data.filter === value}>{label}</option>
			{/each}
		</select>
	</label>
	<Button type="submit" variant="outline" class="h-auto min-h-11 px-4">
		<Search class="size-4" aria-hidden="true" />Cari
	</Button>
</form>

<div class="mb-3 flex flex-col gap-2">
	<FormMessage message={form && 'message' in form ? form.message : null} />
	<FormMessage success message={form && 'success' in form ? form.success : null} />
</div>

{#if data.products.length}
	<ul class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
		{#each data.products as product (product.id)}
			<li
				class="rise lift flex flex-col overflow-hidden rounded-2xl border bg-card shadow-sm shadow-primary/5 sm:rounded-3xl"
			>
				<div class="flex gap-3 p-3 pb-0 sm:flex-col sm:p-0">
					<div
						class="relative size-24 shrink-0 overflow-hidden rounded-xl bg-muted sm:aspect-[4/3] sm:size-auto sm:w-full sm:rounded-none"
					>
						{#if product.images?.[0]?.url}
							<img
								src={product.images[0].url}
								alt=""
								width="400"
								height="300"
								loading="lazy"
								class="size-full object-cover"
							/>
						{:else}
							<span
								class="flex size-full items-center justify-center bg-linear-to-br from-muted to-secondary text-muted-foreground"
							>
								<ImageOff class="size-7" aria-label="Belum ada foto" />
							</span>
						{/if}
					</div>
					<div class="min-w-0 flex-1 sm:px-4">
						<h2 class="line-clamp-2 font-semibold">{product.name}</h2>
						<p class="font-extrabold text-primary tabular-nums sm:text-lg">
							{product.price_is_from ? 'Mulai ' : ''}{formatRupiah(product.price)}
						</p>
						<div class="mt-1 flex flex-wrap items-center gap-2 text-xs">
							<StatusBadge kind="product" value={product.status} />
							{#if !product.available}
								<span
									class="rounded-full bg-destructive/10 px-2.5 py-0.5 font-bold text-destructive"
								>
									Habis
								</span>
							{/if}
						</div>
						{#if product.taken_down_at}
							<p class="mt-1 text-xs text-destructive">
								Diturunkan admin: {product.taken_down_reason}
							</p>
						{/if}
					</div>
				</div>
				{#if writable}
					<div
						class="mt-auto grid grid-cols-2 items-start gap-2 p-3 sm:px-4 sm:pb-4 [&_[data-slot=button]]:min-h-11 [&_[data-slot=button]]:w-full [&_summary]:w-full [&_summary]:justify-center [&>details[open]]:col-span-2"
					>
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
				{:else}
					<div class="pb-3 sm:pb-4"></div>
				{/if}
			</li>
		{/each}
	</ul>
	<Pagination meta={data.meta} />
{:else if data.q || data.filter}
	<Empty
		title="Tidak ada produk yang cocok"
		description="Coba kata kunci atau status lain."
		mascot="santriwati-think"
	>
		<Button variant="outline" href="/toko/produk">Hapus filter</Button>
	</Empty>
{:else if data.meta.total}
	<Empty title="Halaman ini kosong" mascot="santriwati-think">
		<Button variant="outline" href="/toko/produk">Ke halaman pertama</Button>
	</Empty>
{:else}
	<Empty
		title="Belum ada produk"
		description="Tambahkan produk atau jasa pertamamu."
		mascot="santriwati-point"
	>
		{#if writable}<Button href="/toko/produk/baru">Tambah produk</Button>{/if}
	</Empty>
{/if}
