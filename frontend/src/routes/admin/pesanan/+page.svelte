<script lang="ts">
	import type { PageProps } from './$types';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';

	let { data }: PageProps = $props();

	type Item = PageProps['data']['data'][number];

	const statuses =
		'diajukan ditawarkan menunggu_bayar dibayar dikirim selesai komplain direfund batal';
	const options = Object.fromEntries(
		statuses.split(' ').map((value) => [value, statusLabel('order', value).label])
	);
</script>

<PageHeader title="Pesanan" description="Semua pesanan di Forbis." noindex />
<Filters
	fields={[
		{ name: 'q', label: 'Cari pesanan', type: 'search' },
		{ name: 'status', label: 'Status', options },
		{ name: 'business', label: 'ID usaha', type: 'number' },
		{ name: 'buyer', label: 'ID pembeli', type: 'number' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={data.data}
	empty="Belum ada pesanan"
	row={(order: Item) => ({
		title: `Pesanan #${order.id}`,
		href: `/admin/pesanan/${order.id}`,
		amount: order.total,
		status: ['order', order.status],
		lines: [order.business_name ?? `Usaha #${order.business_id}`, formatWib(order.created_at)]
	})}
/>
<Pagination meta={data.meta} />
