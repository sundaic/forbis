<script lang="ts">
	import type { PageProps } from './$types';
	import { Search } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import OrderCard from '#lib/components/toko/OrderCard.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { statusLabel } from '#lib/labels.js';

	let { data }: PageProps = $props();
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader
	title="Pesanan masuk"
	description={`${data.meta.total} pesanan${data.filter || data.q ? ' cocok' : ''}`}
	mascot="kurir-carry"
	noindex
/>

<form
	method="GET"
	role="search"
	class="mb-4 grid grid-cols-[1fr_auto] gap-2 rounded-2xl border bg-card p-2 shadow-sm shadow-primary/5 sm:flex"
>
	<label class="col-span-2 min-w-0 sm:flex-1">
		<span class="sr-only">Cari pesanan</span>
		<input
			type="search"
			name="q"
			value={data.q}
			maxlength="100"
			placeholder="Cari pesanan"
			class="w-full rounded-lg border border-input bg-card px-3 py-2"
		/>
	</label>
	<label>
		<span class="sr-only">Status</span>
		<select name="status" class="w-full rounded-lg border border-input bg-card px-3 py-2">
			<option value="">Semua status</option>
			{#each data.statuses as status (status)}
				<option value={status} selected={data.filter === status}>
					{statusLabel('order', status).label}
				</option>
			{/each}
		</select>
	</label>
	<Button type="submit" variant="outline" class="h-auto min-h-11 px-4">
		<Search class="size-4" aria-hidden="true" />Cari
	</Button>
</form>

{#if data.orders.length}
	<ul class="flex flex-col gap-2 sm:gap-3">
		{#each data.orders as order (order.id)}
			<li class="rise"><OrderCard {order} /></li>
		{/each}
	</ul>
	<Pagination meta={data.meta} />
{:else if data.filter || data.q}
	<Empty title="Tidak ada pesanan yang cocok" mascot="santriwati-think">
		<Button variant="outline" href="/toko/pesanan">Hapus filter</Button>
	</Empty>
{:else if data.meta.total}
	<Empty title="Halaman ini kosong" mascot="santriwati-think">
		<Button variant="outline" href="/toko/pesanan">Ke halaman pertama</Button>
	</Empty>
{:else}
	<Empty
		title="Belum ada pesanan"
		description="Pesanan dari pembeli akan muncul di sini."
		mascot="kurir-carry"
	/>
{/if}
