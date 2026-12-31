<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { Package } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { Badge } from '#lib/components/ui/badge/index.js';
	import { formatRupiah } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Produk" description="Pantau dan turunkan produk yang melanggar." noindex />
<Filters
	fields={[
		{ name: 'q', label: 'Cari nama produk', type: 'search' },
		{
			name: 'status',
			label: 'Status',
			options: { aktif: 'Aktif', draf: 'Draf', nonaktif: 'Nonaktif' }
		},
		{
			name: 'taken_down',
			label: 'Moderasi',
			options: { true: 'Diturunkan', false: 'Tidak diturunkan' }
		}
	]}
/>

{#if data.products.length}
	<RowList
		icon={Package}
		rows={data.products.map((product) => ({
			key: product.id,
			href: resolve('/admin/produk/[id]', { id: String(product.id) }),
			title: product.name,
			details: [product.business.name ?? '', formatRupiah(product.price)],
			status: product.status,
			takenDown: Boolean(product.taken_down_at)
		}))}
	>
		{#snippet badge(row: { status: string; takenDown: boolean })}
			<StatusBadge kind="product" value={row.status} />
			{#if row.takenDown}<Badge variant="destructive">Diturunkan</Badge>{/if}
		{/snippet}
	</RowList>
{:else}
	<Empty
		title="Tidak ada produk"
		description="Coba ubah filter atau kata kuncinya."
		mascot="santri-think"
	/>
{/if}
<Pagination meta={data.meta} />
