<script lang="ts">
	import type { PageProps } from './$types';
	import {
		ArrowDownLeft,
		ArrowUpRight,
		FileText,
		Landmark,
		PauseCircle,
		Wallet
	} from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { STRIPS } from '#lib/components/toko/strips.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';
	import Mascot from '#lib/mascot/Mascot.svelte';

	let { data }: PageProps = $props();

	const KINDS: Record<string, string> = {
		complete: 'Penjualan',
		uncomplete: 'Pembatalan penjualan',
		payout: 'Pencairan',
		payout_reversal: 'Pencairan dikembalikan',
		refund: 'Refund',
		adj: 'Koreksi'
	};
	const hold = $derived(data.balance.hold);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader title="Saldo" noindex />

<section
	class="panel-brand pattern-stars relative mb-4 overflow-hidden rounded-2xl p-4 sm:rounded-3xl sm:p-7"
>
	<div class="rise pr-20 sm:pr-44">
		<p class="flex items-center gap-2 text-sm">
			<Wallet class="size-4" aria-hidden="true" />Saldo bisa dicairkan
		</p>
		<p class="mt-1 text-[clamp(1.75rem,1.2rem+3vw,3rem)] font-extrabold break-words tabular-nums">
			{formatRupiah(data.balance.balance)}
		</p>
	</div>
	<p
		class="mt-3 flex items-start gap-2 rounded-2xl bg-primary-foreground/10 p-3 text-xs sm:mr-44 sm:text-sm"
	>
		<Landmark class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
		<span>
			Pencairan ditransfer oleh tim Forbis ke rekeningmu. Perkiraan biaya transfer
			{formatRupiah(data.balance.payout_bank_fee_estimate)}.
		</span>
	</p>
	<Mascot
		pose="santriwati-cheer"
		class="pop-in absolute top-1 right-0 size-24 sm:top-auto sm:right-4 sm:bottom-0 sm:size-44"
	/>
</section>

{#if data.balance.pending_payout}
	<p class="mb-3 rounded-xl border bg-card p-3 text-sm" role="status">
		Pencairan {formatRupiah(data.balance.pending_payout.amount)} sedang diproses sejak
		{formatWib(data.balance.pending_payout.created_at)}.
	</p>
{/if}
{#if hold.manual || hold.until || hold.open_dispute}
	<ul class="relative mb-3 rounded-2xl border border-gold/60 bg-warning/40 p-3 pl-10 text-sm">
		<li class="absolute top-3.5 left-3 text-warning-foreground" aria-hidden="true">
			<PauseCircle class="size-4" />
		</li>
		{#if hold.manual}<li>Pencairan ditahan: {hold.manual_reason}</li>{/if}
		{#if hold.until}<li>Pencairan ditahan sampai {formatWib(hold.until)}.</li>{/if}
		{#if hold.open_dispute}<li>Pencairan ditahan selama ada komplain terbuka.</li>{/if}
	</ul>
{/if}

<nav aria-label="Riwayat saldo" class="mb-4 flex gap-1 rounded-full bg-muted p-1">
	{#each [['mutasi', 'Mutasi'], ['pencairan', 'Pencairan']] as [tab, label] (tab)}
		<a
			href={`?tab=${tab}`}
			aria-current={data.tab === tab ? 'page' : undefined}
			class={[
				'flex min-h-11 flex-1 items-center justify-center rounded-full text-sm font-semibold',
				data.tab === tab ? 'bg-card text-primary shadow-sm' : 'text-muted-foreground'
			]}
		>
			{label}
		</a>
	{/each}
</nav>

{#if (data.ledger ?? data.payouts)?.meta.total && !(data.ledger ?? data.payouts)?.data.length}
	<Empty title="Halaman ini kosong" mascot="santriwati-think">
		<Button variant="outline" href={`?tab=${data.tab}`}>Ke halaman pertama</Button>
	</Empty>
{:else if data.ledger}
	{#if data.ledger.data.length}
		<ul
			class="divide-y rounded-2xl border bg-card px-3 shadow-sm shadow-primary/5 sm:rounded-3xl sm:px-5"
		>
			{#each data.ledger.data as entry (entry.id)}
				<li class="flex flex-wrap items-start gap-x-3 py-3 text-sm">
					<span
						class={[
							'flex size-9 shrink-0 items-center justify-center rounded-full',
							entry.amount < 0 ? 'bg-destructive/10 text-destructive' : 'bg-primary/10 text-primary'
						]}
						aria-hidden="true"
					>
						{#if entry.amount < 0}
							<ArrowUpRight class="size-4" />
						{:else}
							<ArrowDownLeft class="size-4" />
						{/if}
					</span>
					<div class="min-w-0 flex-1">
						<p class="font-semibold">
							{KINDS[entry.kind] ?? 'Lainnya'}
							{#if entry.order_id}
								<a href={`/toko/pesanan/${entry.order_id}`} class="text-primary underline">
									#{entry.order_id}
								</a>
							{/if}
						</p>
						<p class="text-xs text-muted-foreground">{formatWib(entry.created_at)}</p>
						{#if entry.note}<p class="text-xs">{entry.note}</p>{/if}
						{#if entry.order_total}
							<p class="text-xs text-muted-foreground">
								Total {formatRupiah(entry.order_total)} · diterima {formatRupiah(
									entry.received ?? 0
								)} · infaq {formatRupiah(entry.infaq ?? 0)}
							</p>
						{/if}
					</div>
					<p
						class={[
							'ml-auto font-bold tabular-nums',
							entry.amount < 0 ? 'text-destructive' : 'text-primary'
						]}
					>
						{entry.amount > 0 ? '+' : ''}{formatRupiah(entry.amount)}
					</p>
				</li>
			{/each}
		</ul>
		<Pagination meta={data.ledger.meta} />
	{:else}
		<Empty
			title="Belum ada mutasi"
			description="Penjualan yang selesai akan menambah saldomu."
			mascot="santriwati-think"
		/>
	{/if}
{:else if data.payouts?.data.length}
	<ul class="flex flex-col gap-3">
		{#each data.payouts.data as payout (payout.id)}
			<li class="relative overflow-hidden rounded-2xl border bg-card p-4 pl-5 text-sm">
				<span
					class={[
						'absolute inset-y-0 left-0 w-1.5',
						STRIPS[statusLabel('payout', payout.status).tone]
					]}
					aria-hidden="true"
				></span>
				<div class="flex flex-wrap items-center justify-between gap-2">
					<p class="text-lg font-bold tabular-nums">{formatRupiah(payout.amount)}</p>
					<StatusBadge kind="payout" value={payout.status} />
				</div>
				<p class="text-muted-foreground">
					{formatWib(payout.created_at)} · biaya {formatRupiah(payout.bank_fee)}
				</p>
				<p>
					{payout.bank_snapshot.bank_name}
					{payout.bank_snapshot.bank_account} a.n. {payout.bank_snapshot.bank_holder}
				</p>
				{#if payout.failure_reason}<p class="text-destructive">{payout.failure_reason}</p>{/if}
				{#if payout.proof_file_id}
					<a
						href={`/berkas/${payout.proof_file_id}`}
						target="_blank"
						rel="noopener"
						class="mt-1 inline-flex min-h-11 items-center gap-1 font-semibold text-primary underline"
					>
						<FileText class="size-4" aria-hidden="true" />Bukti transfer
					</a>
				{/if}
			</li>
		{/each}
	</ul>
	<Pagination meta={data.payouts.meta} />
{:else}
	<Empty
		title="Belum ada pencairan"
		description="Pencairan ke rekeningmu akan tercatat di sini."
		mascot="santriwati-point"
	/>
{/if}
