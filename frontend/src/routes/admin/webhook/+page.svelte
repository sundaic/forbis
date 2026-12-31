<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['data'][number];

	const outcomes: Record<string, string> = {
		applied: 'Diterapkan',
		no_change: 'Tidak mengubah apa pun',
		amount_mismatch: 'Nominal tidak cocok',
		unknown_transaction: 'Transaksi tidak dikenal',
		is_test_mismatch: 'Mode uji tidak cocok',
		invalid_payload: 'Isi tidak valid'
	};
</script>

<PageHeader title="Webhook" description="Notifikasi yang dikirim penyedia pembayaran." noindex />
<Notices {form} />
<Filters
	fields={[
		{ name: 'outcome', label: 'Hasil', options: outcomes },
		{ name: 'handled', label: 'Sudah ditangani', options: { ya: 'Sudah', tidak: 'Belum' } }
	]}
/>
<Records
	items={data.data}
	empty="Belum ada notifikasi"
	row={(event: Item) => ({
		title: outcomes[event.outcome] ?? event.outcome,
		amount: event.amount ?? undefined,
		lines: [
			formatWib(event.created_at),
			event.transaction_id && `Transaksi ${event.transaction_id}`,
			!!event.payment_id && `Pembayaran #${event.payment_id}`,
			event.is_test && 'Transaksi uji',
			event.handled_at && `Ditangani ${formatWib(event.handled_at)}`
		]
	})}
>
	{#snippet actions(event: Item)}
		{#if !event.handled_at && !['applied', 'no_change'].includes(event.outcome)}
			<form method="post" action="?/handle" {@attach enhance(busy)}>
				<input type="hidden" name="event_id" value={event.id} />
				<Button type="submit" variant="outline" class="min-h-11">Tandai sudah ditangani</Button>
			</form>
		{/if}
	{/snippet}
</Records>
<Pagination meta={data.meta} />
