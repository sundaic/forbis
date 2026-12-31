<script lang="ts">
	import { CircleCheck, Printer } from '@lucide/svelte';
	import { onMount } from 'svelte';
	import BackLink from '#lib/components/buyer/BackLink.svelte';
	import OrderItems from '#lib/components/buyer/OrderItems.svelte';
	import Empty from '#lib/components/Empty.svelte';
	import Logo from '#lib/components/Logo.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let canPrint = $state(false);
	onMount(() => {
		canPrint = true;
	});
	const rows = $derived(
		data.payment
			? [
					['Nomor pesanan', `#${data.order.id}`],
					['Penjual', data.order.business_name ?? 'Usaha'],
					['Penerima', `${data.order.recipient_name} · ${data.order.recipient_phone}`],
					[
						'Waktu bayar',
						data.payment.paid_at ? formatWib(data.payment.paid_at) : 'Tidak tercatat'
					],
					['Metode', 'QRIS'],
					['ID transaksi', data.payment.transaction_id ?? '-']
				]
			: []
	);
</script>

<svelte:head>
	<title>Bukti pembayaran #{data.order.id} — Forbis</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<BackLink href="/pesanan/{data.order.id}" label="Kembali ke pesanan" />

{#if !data.payment}
	<h1 class="sr-only">Bukti pembayaran</h1>
	<Empty
		title="Belum ada bukti pembayaran"
		description="Bukti muncul setelah pembayaran diterima."
		mascot="santri-think"
	/>
{:else}
	<article
		class="rise mx-auto max-w-xl rounded-2xl border border-t-4 border-t-primary bg-card p-4 shadow-sm sm:rounded-3xl sm:p-8 print:max-w-none print:border-0 print:p-0 print:shadow-none"
	>
		<div class="flex flex-wrap items-center justify-between gap-2 border-b pb-4">
			<Logo />
			<span
				class="flex items-center gap-1.5 rounded-full bg-primary px-3 py-1 text-xs font-bold text-primary-foreground"
			>
				<CircleCheck class="size-4" aria-hidden="true" />
				LUNAS{data.sandbox ? ' (SANDBOX)' : ''}
			</span>
		</div>
		<h1 class="mt-4 text-xl font-bold">Bukti pembayaran</h1>
		<dl class="mt-3 space-y-2 text-sm">
			{#each rows as [label, value] (label)}
				<div class="flex justify-between gap-4">
					<dt class="text-muted-foreground">{label}</dt>
					<dd class="min-w-0 text-right font-medium break-words">{value}</dd>
				</div>
			{/each}
		</dl>
		<div class="mt-4 border-t pt-4">
			<OrderItems
				items={data.order.items}
				subtotal={data.order.subtotal}
				shipping={data.order.shipping_cost}
				infaq={data.order.infaq_amount}
			/>
		</div>
		<p class="mt-4 flex justify-between gap-4 rounded-xl bg-primary/10 p-3 font-bold text-primary">
			<span>Total dibayar</span>
			<span class="tabular-nums">
				{formatRupiah(data.payment.total_amount ?? data.payment.amount)}
			</span>
		</p>
	</article>
	{#if canPrint}
		<div class="mt-4 flex justify-center print:hidden">
			<Button class="h-11 px-6" onclick={() => window.print()}>
				<Printer aria-hidden="true" /> Cetak / simpan PDF
			</Button>
		</div>
	{/if}
{/if}

<style>
	/* Only the receipt goes on paper: no header, footer, banner or bottom bar. */
	@media print {
		:global(body > div > :not(main)) {
			display: none;
		}
	}
</style>
