<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { Store } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import FilterBar from '#lib/components/admin/FilterBar.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Usaha" description="Verifikasi dan pengawasan mitra." noindex />
<FilterBar
	search="Cari nama usaha, pemilik, atau email"
	selects={[{ name: 'status', label: 'Status', options: data.statuses }]}
/>

{#if data.businesses.length}
	<RowList
		rows={data.businesses.map((business) => ({
			key: business.id,
			href: resolve('/admin/usaha/[id]', { id: String(business.id) }),
			title: business.name ?? `Usaha #${business.id}`,
			details: [
				business.owner.name,
				business.owner.email,
				business.city ?? '',
				business.submitted_at ? `Diajukan ${formatWib(business.submitted_at)}` : ''
			],
			status: business.status
		}))}
	>
		{#snippet badge(row: { status: string })}<StatusBadge
				kind="business"
				value={row.status}
			/>{/snippet}
	</RowList>
{:else}
	<Empty title="Tidak ada usaha" description="Coba ubah filter atau kata kuncinya." icon={Store} />
{/if}
<Pagination meta={data.meta} />
