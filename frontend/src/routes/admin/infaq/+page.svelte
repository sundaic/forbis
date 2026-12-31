<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Facts from '#lib/components/admin-money/Facts.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['list']['data'][number];

	const values = $derived(form && 'values' in form ? form.values : undefined);
</script>

<PageHeader title="Infaq" description="Dana infaq terkumpul dan penyalurannya." noindex />
<Notices {form} />

<section class="mb-4 rounded-2xl border bg-card p-4 sm:p-6">
	<p class="text-sm text-muted-foreground">Saldo belum disalurkan</p>
	<p class="mb-4 text-3xl font-bold tabular-nums">{formatRupiah(data.summary.balance)}</p>
	<Facts
		rows={[
			['Terkumpul', formatRupiah(data.summary.collected)],
			['Sudah disalurkan', formatRupiah(data.summary.disbursed)]
		]}
	/>
</section>

<div class="mb-4">
	<Fold title="Catat penyaluran baru" open={!!values}>
		<form
			method="post"
			action="?/disburse"
			enctype="multipart/form-data"
			{@attach enhance(busy)}
			class="grid grid-cols-1 gap-3 sm:grid-cols-2"
		>
			<Field
				name="recipient"
				label="Penerima"
				minlength={2}
				maxlength={150}
				value={values?.recipient}
				required
			/>
			<Field
				name="amount"
				label="Nominal (Rp)"
				type="number"
				min="1"
				value={values?.amount}
				required
			/>
			<Field
				name="bank_fee"
				label="Biaya transfer (Rp)"
				type="number"
				min="0"
				value={values?.bank_fee ?? '0'}
				required
			/>
			<Field name="note" label="Catatan (tampil ke publik)" maxlength={300} value={values?.note} />
			<Field
				name="proof"
				label="Bukti transfer asli"
				hint="Hanya dilihat admin."
				type="file"
				accept="image/*,application/pdf"
				required
			/>
			<Field
				name="public_proof"
				label="Salinan untuk publik"
				hint="Tutup nomor dan nama rekening dulu."
				type="file"
				accept="image/*,application/pdf"
				required
			/>
			<Button type="submit" class="min-h-11 justify-self-start px-5">Lanjut periksa</Button>
		</form>
	</Fold>
</div>

<h2 class="mb-3 text-lg font-bold">Riwayat penyaluran</h2>
<Filters
	fields={[
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>
<Records
	items={data.list.data}
	empty="Belum ada penyaluran"
	row={(item: Item) => ({
		title: item.recipient,
		amount: item.amount,
		lines: [formatWib(item.created_at), item.note, `Biaya ${formatRupiah(item.bank_fee)}`],
		file: [
			['Bukti asli', item.proof_file_id],
			['Salinan publik', item.public_proof_file_id]
		]
	})}
/>
<Pagination meta={data.list.meta} />
