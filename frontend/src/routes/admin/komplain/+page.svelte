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

<PageHeader title="Komplain" description="Putuskan sengketa pembeli dan penjual." noindex />
<Filters
	fields={[
		{ name: 'status', label: 'Status', options: { terbuka: 'Terbuka', selesai: 'Selesai' } }
	]}
/>
<Records
	items={data.data}
	empty="Tidak ada komplain"
	row={(dispute: Item) => ({
		title: `Komplain #${dispute.id} · pesanan #${dispute.order_id}`,
		href: `/admin/komplain/${dispute.id}`,
		status: ['dispute', dispute.status],
		lines: [
			dispute.reason,
			`${dispute.business_name ?? `Usaha #${dispute.business_id}`} · ${formatWib(dispute.created_at)}`,
			dispute.status === 'terbuka' &&
				(dispute.seller_replied ? 'Penjual sudah menjawab' : 'Penjual belum menjawab')
		]
	})}
/>
<Pagination meta={data.meta} />
