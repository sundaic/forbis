<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import {
		BadgeCheck,
		Banknote,
		Bell,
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
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import { busy } from '#lib/forms.js';

	let { data, form }: PageProps = $props();

	const QUEUES = [
		[
			'businesses_review',
			'Usaha menunggu review',
			'/admin/usaha?status=menunggu_review',
			BadgeCheck
		],
		[
			'businesses_countersign',
			'Menunggu tanda tangan',
			'/admin/usaha?status=menunggu_ttd',
			FileSignature
		],
		['disputes_open', 'Komplain terbuka', '/admin/komplain?status=terbuka', MessageSquareWarning],
		['reports_new', 'Laporan baru', '/admin/laporan?status=baru', Flag],
		['tickets_open', 'Tiket belum selesai', '/admin/tiket', LifeBuoy],
		['tickets_overdue', 'Tiket lewat tenggat', '/admin/tiket?overdue=true', Clock],
		['payment_proofs_pending', 'Bukti bayar menunggu', '/admin/bukti-bayar', ReceiptText],
		['refunds_open', 'Refund belum terkirim', '/admin/refund', RotateCcw],
		['payouts_processing', 'Pencairan diproses', '/admin/pencairan?status=diproses', Banknote]
	] as const;

	// A null count is a queue this role may not see.
	const queues = $derived(
		QUEUES.flatMap(([key, label, href, icon]) => {
			const count = data.counts[key];
			return count == null ? [] : [{ key, label, href, icon, count }];
		})
	);
</script>

<PageHeader title="Dasbor admin" description="Antrean yang menunggu kamu kerjakan." noindex />

<ul class="grid grid-cols-2 gap-2 sm:gap-3 xl:grid-cols-3">
	{#each queues as queue (queue.key)}
		<li>
			<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed admin paths with a filter -->
			<a
				href={queue.href}
				class="flex h-full items-center gap-2 rounded-xl border bg-card p-2 hover:border-primary/50 sm:gap-3 sm:rounded-2xl sm:p-4"
			>
				<span
					class={[
						'hidden rounded-xl p-3 sm:block',
						queue.count ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
					]}
					aria-hidden="true"
				>
					<queue.icon class="size-5" />
				</span>
				<span class="min-w-0 flex-1">
					<span class="block text-lg font-bold tabular-nums sm:text-2xl">{queue.count}</span>
					<span class="block text-xs leading-tight text-muted-foreground sm:text-sm">
						{queue.label}
					</span>
				</span>
				<ChevronRight class="hidden size-4 text-muted-foreground sm:block" aria-hidden="true" />
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
		</li>
	{/each}
</ul>

<section class="mt-8" aria-labelledby="alerts-heading">
	<h2 id="alerts-heading" class="mb-3 text-lg font-bold">
		Peringatan sistem ({data.counts.alerts_open})
	</h2>
	<div class="mb-3">
		<FormMessage message={form?.message ?? form?.success} success={Boolean(form?.success)} />
	</div>
	{#if data.alerts.length}
		<ul class="flex flex-col gap-3">
			{#each data.alerts as alert (alert.id)}
				<li class="flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-4">
					<div class="min-w-0 flex-1 basis-60">
						<p class="font-medium break-words">{alert.message}</p>
						<p class="text-sm text-muted-foreground">
							{alert.severity} · {formatWib(alert.created_at)}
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
		<Empty title="Tidak ada peringatan" description="Semua berjalan normal." icon={Bell} />
	{/if}
</section>
