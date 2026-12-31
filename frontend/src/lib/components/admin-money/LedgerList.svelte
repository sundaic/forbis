<!-- Ledger entries with their filters; used by the ledger and the corrections page. -->
<script lang="ts">
	import type { LedgerEntryOut, PageLedgerEntryOut } from '#lib/api/index.js';
	import Pagination from '#lib/components/Pagination.svelte';
	import { formatWib } from '#lib/format.js';
	import { ACCOUNTS } from './accounts.js';
	import Filters from './Filters.svelte';
	import Records from './Records.svelte';

	let { page, empty }: { page: PageLedgerEntryOut; empty: string } = $props();
</script>

<Filters
	fields={[
		{ name: 'account', label: 'Akun', options: ACCOUNTS },
		{ name: 'business', label: 'ID usaha', type: 'number' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={page.data}
	{empty}
	row={(entry: LedgerEntryOut) => ({
		title: ACCOUNTS[entry.account],
		amount: entry.amount,
		lines: [
			`${formatWib(entry.created_at)} · ${entry.event_key}`,
			[
				entry.business_id && `Usaha #${entry.business_id}`,
				entry.order_id && `Pesanan #${entry.order_id}`
			]
				.filter(Boolean)
				.join(' · '),
			entry.note
		]
	})}
/>
<Pagination meta={page.meta} />
