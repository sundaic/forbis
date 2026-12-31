<script lang="ts">
	import type { PageProps } from './$types';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import ManualConfirm from '#lib/components/admin-money/ManualConfirm.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatRupiah, formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['data'][number];

	const options = Object.fromEntries(
		['pending', 'success', 'expired', 'failed'].map((value) => [
			value,
			statusLabel('payment', value).label
		])
	);
</script>

<PageHeader title="Pembayaran" description="Tagihan QRIS dan dana yang masuk." noindex />
<Notices {form} />
<Filters
	fields={[
		{ name: 'status', label: 'Status', options },
		{ name: 'business', label: 'ID usaha', type: 'number' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={data.data}
	empty="Belum ada pembayaran"
	row={(payment: Item) => ({
		title: `Pembayaran #${payment.id}`,
		amount: payment.total_amount ?? payment.amount,
		status: ['payment', payment.status],
		lines: [
			`Pesanan #${payment.order_id} · ${formatWib(payment.created_at)}`,
			payment.transaction_id && `Transaksi ${payment.transaction_id}`,
			payment.credit_amount != null && `Masuk saldo: ${formatRupiah(payment.credit_amount)}`,
			payment.manual_ref && `Ref manual ${payment.manual_ref}`,
			payment.needs_refund && 'Perlu direfund'
		]
	})}
>
	{#snippet actions(payment: Item)}
		{#if payment.status !== 'success' && payment.transaction_id}
			<ManualConfirm paymentId={payment.id} amount={payment.total_amount ?? payment.amount} />
		{/if}
	{/snippet}
</Records>
<Pagination meta={data.meta} />
