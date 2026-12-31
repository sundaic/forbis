<script lang="ts">
	import { ChevronRight, Clock, Package, Store } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { DELIVERY_LABELS, statusLabel } from '#lib/labels.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const tabs = $derived([undefined, ...data.statuses]);
</script>

<PageHeader title="Pesananku" noindex />

<!-- Paths belong to the route contract in docs/frontend.md. -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<nav aria-label="Saring status" class="relative -mx-3 mb-4 overflow-x-auto px-3 sm:-mx-4 sm:px-4">
	<ul class="flex w-max gap-2 py-1">
		{#each tabs as status (status)}
			<li>
				<a
					href={status ? `/pesanan?status=${status}` : '/pesanan'}
					aria-current={data.status === status ? 'page' : undefined}
					class="flex min-h-11 items-center rounded-full border bg-card px-4 text-sm font-semibold whitespace-nowrap aria-[current=page]:border-primary aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
				>
					{status ? statusLabel('order', status).label : 'Semua'}
				</a>
			</li>
		{/each}
	</ul>
</nav>

{#if data.orders.length === 0}
	<Empty
		title={data.status ? 'Tidak ada pesanan di status ini' : 'Belum ada pesanan'}
		description={data.status
			? 'Coba lihat status lain.'
			: 'Yuk, dukung usaha alumni pesantren dengan pesanan pertamamu.'}
		icon={Package}
	>
		{#if data.status}
			<Button variant="outline" class="h-11 px-4" href="/pesanan">Lihat semua pesanan</Button>
		{:else}
			<Button class="h-11 px-4" href="/katalog">Mulai belanja</Button>
		{/if}
	</Empty>
{:else}
	<ul class="grid grid-cols-1 gap-3 lg:grid-cols-2">
		{#each data.orders as order (order.id)}
			<li>
				<a
					href="/pesanan/{order.id}"
					class="flex h-full flex-col gap-3 rounded-2xl border bg-card p-4 transition-shadow hover:shadow-md sm:p-5"
				>
					<div class="flex items-start justify-between gap-2">
						<p class="flex min-w-0 items-center gap-2 font-bold">
							<Store class="size-4 shrink-0 text-primary" aria-hidden="true" />
							<span class="truncate">{order.business_name ?? 'Usaha'}</span>
						</p>
						<StatusBadge kind="order" value={order.status} />
					</div>
					<p class="text-sm text-muted-foreground">
						Pesanan #{order.id} · {DELIVERY_LABELS[order.delivery_method] ?? 'Lainnya'}<br />
						{formatWib(order.created_at)}
					</p>
					{#if order.deadline_at && ['ditawarkan', 'menunggu_bayar'].includes(order.status)}
						<p class="flex items-center gap-1.5 text-sm font-medium text-warning-foreground">
							<Clock class="size-4 shrink-0" aria-hidden="true" />
							Sebelum {formatWib(order.deadline_at)}
						</p>
					{/if}
					<div class="mt-auto flex items-center justify-between border-t pt-3">
						<p class="text-lg font-bold text-primary tabular-nums">{formatRupiah(order.total)}</p>
						<span class="flex items-center text-sm font-semibold text-primary">
							Detail <ChevronRight class="size-4" aria-hidden="true" />
						</span>
					</div>
				</a>
			</li>
		{/each}
	</ul>
	<Pagination meta={data.meta} />
{/if}
