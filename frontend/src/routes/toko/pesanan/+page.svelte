<script lang="ts">
	import type { PageProps } from './$types';
	import { ChevronRight, Search, ShoppingBag } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { DELIVERY_LABELS, statusLabel } from '#lib/labels.js';

	let { data }: PageProps = $props();
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader title="Pesanan masuk" noindex />

<form method="GET" role="search" class="mb-4 flex flex-wrap gap-2">
	<label class="min-w-48 flex-1">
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
		<select name="status" class="rounded-lg border border-input bg-card px-3 py-2">
			<option value="">Semua status</option>
			{#each data.statuses as status (status)}
				<option value={status} selected={data.filter === status}>
					{statusLabel('order', status).label}
				</option>
			{/each}
		</select>
	</label>
	<Button type="submit" variant="outline"><Search class="size-4" aria-hidden="true" />Cari</Button>
</form>

{#if data.orders.length}
	<ul class="flex flex-col gap-3">
		{#each data.orders as order (order.id)}
			<li>
				<a
					href={`/toko/pesanan/${order.id}`}
					class="flex items-center gap-3 rounded-2xl border bg-card p-4 hover:border-primary"
				>
					<span class="min-w-0 flex-1">
						<span class="flex flex-wrap items-center gap-2">
							<span class="font-bold">Pesanan #{order.id}</span>
							<StatusBadge kind="order" value={order.status} />
						</span>
						<span class="block text-xs text-muted-foreground">
							{formatWib(order.created_at)} · {DELIVERY_LABELS[order.delivery_method]}
						</span>
						<span class="block font-semibold text-primary tabular-nums">
							{formatRupiah(order.total)}
						</span>
					</span>
					<ChevronRight class="size-5 shrink-0" aria-hidden="true" />
				</a>
			</li>
		{/each}
	</ul>
	<Pagination meta={data.meta} />
{:else if data.filter || data.q}
	<Empty title="Tidak ada pesanan yang cocok" icon={Search}>
		<Button variant="outline" href="/toko/pesanan">Hapus filter</Button>
	</Empty>
{:else if data.meta.total}
	<Empty title="Halaman ini kosong" icon={Search}>
		<Button variant="outline" href="/toko/pesanan">Ke halaman pertama</Button>
	</Empty>
{:else}
	<Empty
		title="Belum ada pesanan"
		description="Pesanan dari pembeli akan muncul di sini."
		icon={ShoppingBag}
	/>
{/if}
