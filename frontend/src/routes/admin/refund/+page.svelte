<script lang="ts">
	import type { PageProps } from './$types';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();

	type Item = PageProps['data']['data'][number];
</script>

<PageHeader title="Refund" description="Pengembalian dana ke pembeli." noindex />
<Filters
	fields={[
		{
			name: 'status',
			label: 'Status',
			options: { menunggu_data: 'Menunggu data', diproses: 'Diproses', terkirim: 'Terkirim' }
		},
		{ name: 'business', label: 'ID usaha', type: 'number' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={data.data}
	empty="Belum ada refund"
	row={(refund: Item) => ({
		title: `Refund #${refund.id} · pesanan #${refund.order_id}`,
		href: `/admin/refund/${refund.id}`,
		amount: refund.amount,
		status: ['refund', refund.status],
		lines: [
			formatWib(refund.created_at),
			refund.destination
				? `${refund.destination.bank_name} ${refund.destination.account_number} a.n. ${refund.destination.account_holder}`
				: 'Pembeli belum mengisi rekening'
		]
	})}
/>
<Pagination meta={data.meta} />
