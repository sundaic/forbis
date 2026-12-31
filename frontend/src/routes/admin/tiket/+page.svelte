<script lang="ts">
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { LifeBuoy } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import RowList from '#lib/components/admin/RowList.svelte';
	import TicketBadge from '#lib/components/admin/TicketBadge.svelte';
	import { TICKET_KIND_LABELS } from '#lib/components/admin/labels.js';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader
	title="Tiket"
	description="Pengaduan, keberatan, dan permintaan data pribadi."
	noindex
/>
<Filters
	fields={[
		{
			name: 'status',
			label: 'Status',
			options: {
				baru: 'Baru',
				diproses: 'Diproses',
				menunggu_pengguna: 'Menunggu pengguna',
				selesai: 'Selesai'
			}
		},
		{ name: 'kind', label: 'Jenis', options: TICKET_KIND_LABELS },
		{
			name: 'overdue',
			label: 'Tenggat',
			options: { true: 'Lewat tenggat', false: 'Masih dalam tenggat' }
		}
	]}
/>

{#if data.tickets.length}
	<RowList
		icon={LifeBuoy}
		rows={data.tickets.map((ticket) => ({
			key: ticket.id,
			href: resolve('/admin/tiket/[id]', { id: String(ticket.id) }),
			title: ticket.subject,
			details: [
				`#${ticket.id}`,
				TICKET_KIND_LABELS[ticket.kind],
				ticket.user_name,
				formatWib(ticket.created_at)
			],
			status: ticket.status,
			overdue: ticket.overdue
		}))}
	>
		{#snippet badge(row: { status: string; overdue: boolean })}<TicketBadge
				status={row.status}
				overdue={row.overdue}
			/>{/snippet}
	</RowList>
{:else}
	<Empty
		title="Tidak ada tiket"
		description="Tidak ada tiket untuk filter ini."
		mascot="santriwati-cheer"
	/>
{/if}
<Pagination meta={data.meta} />
