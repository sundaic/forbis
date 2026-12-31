<!-- The order's state told by a cast member, with the next deadline. -->
<script lang="ts">
	import { Clock } from '@lucide/svelte';
	import type { OrderDetail } from '#lib/api/index.js';
	import { formatWib } from '#lib/format.js';
	import MascotStage from '#lib/mascot/MascotStage.svelte';
	import { orderLook } from './status.js';

	let { order }: { order: OrderDetail } = $props();

	const DEADLINE: Record<string, string> = {
		diajukan: 'Penjual mengirim penawaran paling lambat',
		ditawarkan: 'Setujui penawaran sebelum',
		menunggu_bayar: 'Bayar sebelum',
		dikirim: 'Selesai otomatis pada'
	};
	const look = $derived(orderLook(order.status, order.delivery_method));
</script>

<div
	class="panel-brand pattern-stars rise flex items-center gap-2 overflow-hidden rounded-2xl p-3 sm:gap-5 sm:rounded-3xl sm:p-5"
>
	<!-- The stage is built once per mount, so a new status needs a new one. -->
	{#key order.status}
		<MascotStage who={look.who} action={look.action} pose={look.pose} class="size-24 sm:size-40" />
	{/key}
	<div class="min-w-0 flex-1 space-y-2 sm:space-y-3">
		<div
			class="pop-in relative rounded-2xl bg-card p-3 text-sm font-semibold text-foreground sm:max-w-md sm:p-4 sm:text-base"
		>
			<span
				class="absolute top-1/2 -left-1.5 size-3 -translate-y-1/2 rotate-45 bg-card"
				aria-hidden="true"
			></span>
			<p>{look.speech}</p>
		</div>
		{#if order.deadline_at && DEADLINE[order.status]}
			<p
				class="flex w-fit items-start gap-1.5 rounded-xl bg-warning px-3 py-1.5 text-xs font-semibold text-warning-foreground sm:text-sm"
			>
				<Clock class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
				<span>{DEADLINE[order.status]} {formatWib(order.deadline_at)}</span>
			</p>
		{/if}
	</div>
</div>
