<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import { Scale } from '@lucide/svelte';
	import Section from '#lib/components/admin/Section.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['data'][number];

	const values = $derived(form && 'values' in form ? form.values : undefined);
	const balances = [
		['buatqris_balance', 'Saldo BuatQris (Rp)'],
		['bank_balance', 'Saldo rekening bank (Rp)'],
		['in_transit', 'Dana dalam perjalanan (Rp)']
	] as const;
</script>

<PageHeader
	title="Rekonsiliasi"
	description="Cocokkan uang nyata dengan buku. Wajib selisih nol dalam 24 jam sebelum pencairan."
	noindex
/>
<Notices {form} />

<Section title="Cocokkan saldo" icon={Scale} class="mb-6">
	<form
		method="post"
		action="?/reconcile"
		{@attach enhance(busy)}
		class="grid grid-cols-1 gap-3 sm:grid-cols-2"
	>
		{#each balances as [name, label] (name)}
			<Field {name} {label} type="number" min="0" value={values?.[name]} required />
		{/each}
		<Field name="note" label="Catatan" maxlength={300} value={values?.note} />
		<Button type="submit" class="min-h-11 justify-self-start px-5">Cocokkan</Button>
	</form>
</Section>

<h2 class="mb-3 text-lg font-bold">Riwayat</h2>
<Filters
	fields={[
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={data.data}
	empty="Belum pernah direkonsiliasi"
	row={(item: Item) => ({
		title: item.difference === 0 ? 'Cocok' : `Selisih ${formatRupiah(item.difference)}`,
		amount: item.expected,
		lines: [
			formatWib(item.created_at),
			`BuatQris ${formatRupiah(item.buatqris_balance)} · Bank ${formatRupiah(item.bank_balance)} · Perjalanan ${formatRupiah(item.in_transit)}`,
			item.note
		]
	})}
/>
<Pagination meta={data.meta} />
