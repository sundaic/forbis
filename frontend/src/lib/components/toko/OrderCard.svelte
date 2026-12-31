<script lang="ts">
	import { ChevronRight } from '@lucide/svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { DELIVERY_LABELS, statusLabel } from '#lib/labels.js';
	import { STRIPS } from './strips.js';

	let {
		order
	}: {
		order: {
			id: number;
			status: string;
			total: number;
			created_at: string;
			delivery_method: string;
		};
	} = $props();
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<a
	href={`/toko/pesanan/${order.id}`}
	class="lift relative flex items-center gap-3 overflow-hidden rounded-2xl border bg-card p-3 pl-5 shadow-sm shadow-primary/5 hover:border-primary sm:p-4 sm:pl-6"
>
	<span
		class={['absolute inset-y-0 left-0 w-1.5', STRIPS[statusLabel('order', order.status).tone]]}
		aria-hidden="true"
	></span>
	<span class="min-w-0 flex-1">
		<span class="flex flex-wrap items-center gap-x-2 gap-y-1">
			<span class="font-bold">Pesanan #{order.id}</span>
			<StatusBadge kind="order" value={order.status} />
		</span>
		<span class="mt-0.5 block text-xs text-muted-foreground">
			{formatWib(order.created_at)} · {DELIVERY_LABELS[order.delivery_method]}
		</span>
	</span>
	<span class="shrink-0 font-bold text-primary tabular-nums">{formatRupiah(order.total)}</span>
	<ChevronRight class="hidden size-5 shrink-0 text-muted-foreground sm:block" aria-hidden="true" />
</a>
