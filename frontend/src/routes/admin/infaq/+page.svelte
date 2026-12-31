<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import { HandCoins } from '@lucide/svelte';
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

<section
	class="panel-brand pattern-stars mb-3 overflow-hidden rounded-2xl p-4 sm:rounded-3xl sm:p-6"
>
	<p class="flex items-center gap-2 text-sm text-primary-foreground/85">
		<HandCoins class="size-4" aria-hidden="true" /> Saldo belum disalurkan
	</p>
	<p class="mb-3 text-3xl font-extrabold break-words tabular-nums sm:text-4xl">
		{formatRupiah(data.summary.balance)}
	</p>
	<dl class="grid grid-cols-1 gap-2 min-[22rem]:grid-cols-2">
		{#each [['Terkumpul', data.summary.collected], ['Sudah disalurkan', data.summary.disbursed]] as const as [label, amount] (label)}
			<div class="rounded-xl bg-white/10 px-3 py-2">
				<dt class="text-xs text-primary-foreground/85">{label}</dt>
				<dd class="font-bold break-words tabular-nums">{formatRupiah(amount)}</dd>
			</div>
		{/each}
	</dl>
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
