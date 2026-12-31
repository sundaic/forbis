<script lang="ts">
	import type { PageProps } from './$types';
	import { FileText, ReceiptText, Wallet } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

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

<section class="pattern-stars mb-4 rounded-2xl bg-primary p-5 text-primary-foreground sm:p-6">
	<p class="flex items-center gap-2 text-sm">
		<Wallet class="size-4" aria-hidden="true" />Saldo bisa dicairkan
	</p>
	<p class="mt-1 text-3xl font-bold tabular-nums">{formatRupiah(data.balance.balance)}</p>
	<p class="mt-2 text-sm">
		Pencairan ditransfer oleh tim Forbis ke rekeningmu. Perkiraan biaya transfer
		{formatRupiah(data.balance.payout_bank_fee_estimate)}.
	</p>
</section>

{#if data.balance.pending_payout}
	<p class="mb-3 rounded-xl border bg-card p-3 text-sm" role="status">
		Pencairan {formatRupiah(data.balance.pending_payout.amount)} sedang diproses sejak
		{formatWib(data.balance.pending_payout.created_at)}.
	</p>
{/if}
{#if hold.manual || hold.until || hold.open_dispute}
	<ul class="mb-3 rounded-xl border border-gold/50 bg-warning/40 p-3 text-sm">
		{#if hold.manual}<li>Pencairan ditahan: {hold.manual_reason}</li>{/if}
		{#if hold.until}<li>Pencairan ditahan sampai {formatWib(hold.until)}.</li>{/if}
		{#if hold.open_dispute}<li>Pencairan ditahan selama ada komplain terbuka.</li>{/if}
	</ul>
{/if}

<nav aria-label="Riwayat saldo" class="mb-4 flex gap-1 rounded-xl bg-muted p-1">
	{#each [['mutasi', 'Mutasi'], ['pencairan', 'Pencairan']] as [tab, label] (tab)}
		<a
			href={`?tab=${tab}`}
			aria-current={data.tab === tab ? 'page' : undefined}
			class={[
				'flex min-h-11 flex-1 items-center justify-center rounded-lg text-sm font-semibold',
				data.tab === tab ? 'bg-card shadow-sm' : 'text-muted-foreground'
			]}
		>
			{label}
		</a>
	{/each}
</nav>

{#if (data.ledger ?? data.payouts)?.meta.total && !(data.ledger ?? data.payouts)?.data.length}
	<Empty title="Halaman ini kosong" icon={ReceiptText}>
		<Button variant="outline" href={`?tab=${data.tab}`}>Ke halaman pertama</Button>
	</Empty>
{:else if data.ledger}
	{#if data.ledger.data.length}
		<ul class="divide-y rounded-2xl border bg-card px-4">
			{#each data.ledger.data as entry (entry.id)}
				<li class="flex flex-wrap justify-between gap-x-3 py-3 text-sm">
					<div>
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
							'font-bold tabular-nums',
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
			icon={ReceiptText}
		/>
	{/if}
{:else if data.payouts?.data.length}
	<ul class="flex flex-col gap-3">
		{#each data.payouts.data as payout (payout.id)}
			<li class="rounded-2xl border bg-card p-4 text-sm">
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
		icon={Wallet}
	/>
{/if}
