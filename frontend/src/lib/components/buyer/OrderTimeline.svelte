<script lang="ts">
	import { Check, CircleAlert } from '@lucide/svelte';
	import type { EventOut } from '#lib/api/index.js';
	import { formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';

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
		<li class="relative flex gap-3 pb-5 last:pb-0" aria-current={step.current ? 'step' : undefined}>
			{#if index < steps.length - 1}
				<span
					class={[
						'absolute top-7 bottom-0 left-[0.8125rem] w-0.5',
						steps[index + 1].done ? 'bg-primary' : 'bg-border'
					]}
					aria-hidden="true"
				></span>
			{/if}
			<span
				class={[
					'flex size-7 shrink-0 items-center justify-center rounded-full border-2',
					step.problem
						? 'border-destructive bg-destructive/10 text-destructive'
						: step.done
							? 'border-primary bg-primary text-primary-foreground'
							: 'border-border bg-card',
					step.current && 'ring-4 ring-ring/20'
				]}
				aria-hidden="true"
			>
				{#if step.problem}
					<CircleAlert class="size-4" />
				{:else if step.done}
					<Check class="size-4" />
				{/if}
			</span>
			<div class="pt-0.5">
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
