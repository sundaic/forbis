<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import EligibleList from '#lib/components/admin-money/EligibleList.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['payouts']['data'][number];
</script>

<PageHeader title="Pencairan" description="Transfer saldo penjual ke rekeningnya." noindex />
<Notices {form} />

<section aria-labelledby="ready" class="mb-6">
	<h2 id="ready" class="mb-3 text-lg font-bold">Siap dicairkan ({data.eligible.meta.total})</h2>
	<EligibleList items={data.eligible.data} />
	{#if data.eligible.meta.total > data.eligible.data.length}
		<p class="mt-2 text-sm text-muted-foreground">
			Menampilkan {data.eligible.data.length} usaha; sisanya muncul setelah ini dicairkan.
		</p>
	{/if}
	<div class="mt-3">
		<Fold title="Tahan atau lepas pencairan sebuah usaha">
			<form
				method="post"
				action="?/hold"
				{@attach enhance(busy)}
				class="grid grid-cols-1 gap-3 sm:grid-cols-2"
			>
				<Field name="business_id" label="ID usaha" type="number" min="1" required />
				<Field
					name="mode"
					label="Tindakan"
					required
					options={[
						{ value: 'hold', label: 'Tahan' },
						{ value: 'release', label: 'Lepas penahanan' }
					]}
				/>
				<Field name="reason" label="Alasan" minlength={3} maxlength={300} required />
				<div class="flex items-end">
					<Button type="submit" variant="outline" class="min-h-11 px-5">Simpan</Button>
				</div>
			</form>
		</Fold>
	</div>
</section>

<section aria-labelledby="history">
	<h2 id="history" class="mb-3 text-lg font-bold">Riwayat pencairan</h2>
	<Filters
		fields={[
			{
				name: 'status',
				label: 'Status',
				options: { diproses: 'Diproses', terkirim: 'Terkirim', gagal: 'Gagal' }
			},
			{ name: 'business', label: 'ID usaha', type: 'number' },
			{ name: 'from', label: 'Dari tanggal', type: 'date' },
			{ name: 'to', label: 'Sampai tanggal', type: 'date' }
		]}
	/>
	<Records
		items={data.payouts.data}
		empty="Belum ada pencairan"
		row={(payout: Item) => ({
			title: `Pencairan #${payout.id}`,
			href: `/admin/pencairan/${payout.id}?usaha=${payout.business_id}`,
			amount: payout.amount,
			status: ['payout', payout.status],
			lines: [
				`Usaha #${payout.business_id} · ${payout.bank_snapshot.bank_name} a.n. ${payout.bank_snapshot.bank_holder}`,
				formatWib(payout.created_at)
			]
		})}
	/>
	<Pagination meta={data.payouts.meta} />
</section>
