<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import {
		BadgeCheck,
		Banknote,
		ChevronRight,
		Clock,
		FileSignature,
		Flag,
		LifeBuoy,
		MessageSquareWarning,
		ReceiptText,
		RotateCcw
	} from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import { busy } from '#lib/forms.js';

	let { data, form }: PageProps = $props();

	const QUEUES = [
		[
			'businesses_review',
			'Usaha menunggu review',
			'/admin/usaha?status=menunggu_review',
			BadgeCheck,
			'primary'
		],
		[
			'businesses_countersign',
			'Menunggu tanda tangan',
			'/admin/usaha?status=menunggu_ttd',
			FileSignature,
			'primary'
		],
		[
			'disputes_open',
			'Komplain terbuka',
			'/admin/komplain?status=terbuka',
			MessageSquareWarning,
			'danger'
		],
		['reports_new', 'Laporan baru', '/admin/laporan?status=baru', Flag, 'warning'],
		['tickets_open', 'Tiket belum selesai', '/admin/tiket', LifeBuoy, 'primary'],
		['tickets_overdue', 'Tiket lewat tenggat', '/admin/tiket?overdue=true', Clock, 'danger'],
		[
			'payment_proofs_pending',
			'Bukti bayar menunggu',
			'/admin/bukti-bayar',
			ReceiptText,
			'warning'
		],
		['refunds_open', 'Refund belum terkirim', '/admin/refund', RotateCcw, 'warning'],
		[
			'payouts_processing',
			'Pencairan diproses',
			'/admin/pencairan?status=diproses',
			Banknote,
			'primary'
		]
	] as const;

	const TONES = {
		primary: ['border-l-primary', 'bg-primary/10 text-primary'],
		warning: ['border-l-gold', 'bg-warning text-warning-foreground'],
		danger: ['border-l-destructive', 'bg-destructive/10 text-destructive']
	} as const;

	// A null count is a queue this role may not see.
	const queues = $derived(
		QUEUES.flatMap(([key, label, href, icon, tone]) => {
			const count = data.counts[key];
			return count == null ? [] : [{ key, label, href, icon, tone, count }];
		})
	);
	const waiting = $derived(queues.filter((queue) => queue.count).length);
</script>

<svelte:head>
	<title>Dasbor admin — Forbis</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div
	class="panel-brand pattern-stars mb-3 flex items-center justify-between gap-3 overflow-hidden rounded-2xl px-4 py-3 sm:mb-4 sm:rounded-3xl sm:px-6"
>
	<div class="rise min-w-0">
		<h1 class="text-xl font-extrabold tracking-tight sm:text-3xl">Dasbor admin</h1>
		<p class="text-sm text-primary-foreground/85 sm:text-base">
			{waiting ? `${waiting} antrean menunggu kamu kerjakan.` : 'Semua antrean kosong.'}
		</p>
	</div>
	<Mascot pose="santri-point" class="pop-in size-16 shrink-0 sm:size-28" />
</div>

<ul class="grid grid-cols-2 gap-2 sm:gap-3 xl:grid-cols-3">
	{#each queues as queue (queue.key)}
		{const tone = $derived(TONES[queue.tone])}
		<li class="min-w-0">
			<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed admin paths with a filter -->
			<a
				href={queue.href}
				class={[
					'lift flex h-full items-center gap-2 rounded-2xl border border-l-4 bg-card p-2 shadow-sm hover:border-primary/50 sm:gap-3 sm:p-4',
					queue.count ? tone[0] : 'border-l-border'
				]}
			>
				<span
					class={[
						'shrink-0 rounded-xl p-2 sm:p-3',
						queue.count ? tone[1] : 'bg-muted text-muted-foreground'
					]}
					aria-hidden="true"
				>
					<queue.icon class="size-4 sm:size-5" />
				</span>
				<span class="min-w-0 flex-1">
					<span
						class={[
							'block text-xl font-extrabold tabular-nums sm:text-3xl',
							!queue.count && 'text-muted-foreground'
						]}
					>
						{queue.count}
					</span>
					<span class="block text-xs leading-tight break-words text-muted-foreground sm:text-sm">
						{queue.label}
					</span>
				</span>
				<ChevronRight class="hidden size-4 text-muted-foreground sm:block" aria-hidden="true" />
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
		</li>
	{/each}
</ul>

<section class="mt-6" aria-labelledby="alerts-heading">
	<h2 id="alerts-heading" class="mb-3 text-lg font-bold">
		Peringatan sistem ({data.counts.alerts_open})
	</h2>
	<div class="mb-3">
		<FormMessage message={form?.message ?? form?.success} success={Boolean(form?.success)} />
	</div>
	{#if data.alerts.length}
		<ul class="flex flex-col gap-2">
			{#each data.alerts as alert (alert.id)}
				<li
					class="flex flex-wrap items-center gap-3 rounded-2xl border border-l-4 border-l-gold bg-card p-3 shadow-sm sm:px-4"
				>
					<div class="min-w-0 flex-1 basis-60">
						<p class="font-medium break-words">{alert.message}</p>
						<p class="text-sm text-muted-foreground">
							{alert.severity === 'high' ? 'Penting' : alert.severity} · {formatWib(
								alert.created_at
							)}
						</p>
					</div>
					<form method="post" action="?/ack" {@attach enhance(busy)}>
						<input type="hidden" name="alert_id" value={alert.id} />
						<Button type="submit" variant="outline" class="min-h-11 px-4">Sudah dilihat</Button>
					</form>
				</li>
			{/each}
		</ul>
	{:else}
		<Empty
			title="Tidak ada peringatan"
			description="Semua berjalan normal."
			mascot="santriwati-cheer"
		/>
	{/if}
</section>
