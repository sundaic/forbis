<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { Store } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Usaha" description="Verifikasi dan pengawasan mitra." noindex />
<Filters
	fields={[
		{ name: 'q', label: 'Cari nama usaha, pemilik, atau email', type: 'search' },
		{
			name: 'status',
			label: 'Status',
			options: Object.fromEntries(data.statuses.map((s) => [s.value, s.label]))
		}
	]}
/>

{#if data.businesses.length}
	<RowList
		icon={Store}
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
	<Empty
		title="Tidak ada usaha"
		description="Coba ubah filter atau kata kuncinya."
		mascot="santri-think"
	/>
{/if}
<Pagination meta={data.meta} />
