<script lang="ts">
	import { Check } from '@lucide/svelte';
	import type { EventOut } from '#lib/api/index.js';
	import { formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';
	import { orderLook } from './status.js';

	let { status, events }: { status: string; events: EventOut[] } = $props();

	const PATH = ['diajukan', 'ditawarkan', 'menunggu_bayar', 'dibayar', 'dikirim', 'selesai'];
	const STEP: Record<string, string> = {
		diajukan: 'Pesanan dikirim ke penjual',
		ditawarkan: 'Penawaran harga',
		menunggu_bayar: 'Menunggu pembayaran',
		dibayar: 'Pembayaran diterima',
		dikirim: 'Dikirim / siap diambil',
		selesai: 'Selesai'
	};

	const steps = $derived.by(() => {
		const onPath = PATH.indexOf(status);
		const reached = events.map((event) => event.to_status);
		// Off the path (complaint, refund, cancelled): only what happened, then where it is now.
		const values =
			onPath >= 0 ? PATH : [...PATH.filter((value) => reached.includes(value)), status];
		return values.map((value, index) => ({
			value,
			label: STEP[value] ?? statusLabel('order', value).label,
			at: events.findLast((event) => event.to_status === value)?.created_at,
			done: onPath < 0 || index <= onPath,
			current: value === status,
			problem: onPath < 0 && value === status
		}));
	});
	const ACTOR: Record<string, string> = {
		pembeli: 'Kamu',
		penjual: 'Penjual',
		admin: 'Admin',
		sistem: 'Sistem'
	};
</script>

<ol>
	{#each steps as step, index (step.value)}
		{const Icon = $derived(orderLook(step.value).icon)}
		<li class="relative flex gap-3 pb-3 last:pb-0" aria-current={step.current ? 'step' : undefined}>
			{#if index < steps.length - 1}
				<span
					class={[
						'absolute top-9 bottom-0 left-[0.9375rem] w-0.5 rounded-full',
						steps[index + 1].done ? 'bg-primary' : 'bg-border'
					]}
					aria-hidden="true"
				></span>
			{/if}
			<span
				class={[
					'mt-1 flex size-8 shrink-0 items-center justify-center rounded-full border-2',
					step.problem
						? 'border-destructive bg-destructive/10 text-destructive'
						: step.current
							? 'border-gold bg-primary text-primary-foreground ring-4 ring-gold/25'
							: step.done
								? 'border-primary bg-primary/10 text-primary'
								: 'border-border bg-card text-muted-foreground'
				]}
				aria-hidden="true"
			>
				{#if step.done && !step.current}
					<Check class="size-4" />
				{:else}
					<Icon class="size-4" />
				{/if}
			</span>
			<div
				class={[
					'min-w-0 flex-1 rounded-xl px-2.5 py-1.5',
					step.current && (step.problem ? 'bg-destructive/10' : 'bg-primary/10')
				]}
			>
				<p class={['text-sm font-semibold', !step.done && 'text-muted-foreground']}>
					{step.label}
					<span class="sr-only">{step.done ? '(sudah)' : '(belum)'}</span>
				</p>
				{#if step.at}<p class="text-xs text-muted-foreground">{formatWib(step.at)}</p>{/if}
			</div>
		</li>
	{/each}
</ol>

<details class="mt-4 border-t pt-2">
	<summary class="flex min-h-11 cursor-pointer items-center text-sm font-semibold text-primary">
		Lihat riwayat lengkap
	</summary>
	<ul class="space-y-3 pt-1">
		{#each events as event, index (index)}
			<li class="text-sm">
				<p class="font-medium">
					{ACTOR[event.actor] ?? event.actor}: {statusLabel('order', event.to_status).label}
				</p>
				{#if event.reason}<p class="whitespace-pre-line">{event.reason}</p>{/if}
				<p class="text-xs text-muted-foreground">{formatWib(event.created_at)}</p>
			</li>
		{/each}
	</ul>
</details>
