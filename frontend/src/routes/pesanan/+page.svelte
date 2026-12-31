<script lang="ts">
	import { ChevronRight, Clock } from '@lucide/svelte';
	import { orderLook, TONE_STRIP, TONE_TILE } from '#lib/components/buyer/status.js';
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

<PageHeader
	title="Pesananku"
	description="Pantau pesananmu dari usaha alumni."
	mascot="kurir-carry"
	noindex
/>

<!-- Paths belong to the route contract in docs/frontend.md. -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<nav
	aria-label="Saring status"
	class="relative -mx-3 mb-4 [scrollbar-width:none] overflow-x-auto px-3 sm:-mx-4 sm:px-4"
>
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
		mascot={data.status ? 'santri-think' : 'santriwati-wave'}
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
			{const tone = $derived(statusLabel('order', order.status).tone)}
			{const Icon = $derived(orderLook(order.status).icon)}
			<li class="reveal">
				<a
					href="/pesanan/{order.id}"
					class="lift relative flex h-full flex-col gap-2 overflow-hidden rounded-2xl border bg-card p-3 pl-4 shadow-sm sm:gap-3 sm:p-5 sm:pl-6"
				>
					<span class={['absolute inset-y-0 left-0 w-1.5', TONE_STRIP[tone]]} aria-hidden="true"
					></span>
					<div class="flex items-start gap-3">
						<span
							class={[
								'flex size-10 shrink-0 items-center justify-center rounded-xl sm:size-12',
								TONE_TILE[tone]
							]}
							aria-hidden="true"
						>
							<Icon class="size-5 sm:size-6" />
						</span>
						<div class="min-w-0 flex-1">
							<p class="truncate font-bold">{order.business_name ?? 'Usaha'}</p>
							<p class="text-xs text-muted-foreground sm:text-sm">
								Pesanan #{order.id} · {DELIVERY_LABELS[order.delivery_method] ?? 'Lainnya'}<br />
								{formatWib(order.created_at)}
							</p>
						</div>
					</div>
					<div><StatusBadge kind="order" value={order.status} /></div>
					{#if order.deadline_at && ['ditawarkan', 'menunggu_bayar'].includes(order.status)}
						<p
							class="flex items-start gap-1.5 rounded-lg bg-warning px-2.5 py-1.5 text-xs font-semibold text-warning-foreground sm:text-sm"
						>
							<Clock class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
							Sebelum {formatWib(order.deadline_at)}
						</p>
					{/if}
					<div class="mt-auto flex items-center justify-between border-t pt-2 sm:pt-3">
						<p class="text-lg font-extrabold text-primary tabular-nums">
							{formatRupiah(order.total)}
						</p>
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
