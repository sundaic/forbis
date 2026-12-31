<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { Package } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import FilterBar from '#lib/components/admin/FilterBar.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { Badge } from '#lib/components/ui/badge/index.js';
	import { formatRupiah } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Produk" description="Pantau dan turunkan produk yang melanggar." noindex />
<FilterBar
	search="Cari nama produk"
	selects={[
		{
			name: 'status',
			label: 'Status',
			options: [
				{ value: 'aktif', label: 'Aktif' },
				{ value: 'draf', label: 'Draf' },
				{ value: 'nonaktif', label: 'Nonaktif' }
			]
		},
		{
			name: 'taken_down',
			label: 'Moderasi',
			options: [
				{ value: 'true', label: 'Diturunkan' },
				{ value: 'false', label: 'Tidak diturunkan' }
			]
		}
	]}
/>

{#if data.products.length}
	<RowList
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
		icon={Package}
	/>
{/if}
<Pagination meta={data.meta} />
