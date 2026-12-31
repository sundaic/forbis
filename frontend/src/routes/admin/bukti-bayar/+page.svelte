<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import ManualConfirm from '#lib/components/admin-money/ManualConfirm.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Records from '#lib/components/admin-money/Records.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	type Item = PageProps['data']['data'][number];
</script>

<PageHeader
	title="Bukti bayar"
	description="Bukti yang diunggah pembeli. Awalnya hanya yang menunggu keputusan."
	noindex
/>
<Notices {form} />
<Filters
	fields={[
		{
			name: 'status',
			label: 'Status',
			options: { menunggu: 'Menunggu', diterima: 'Diterima', ditolak: 'Ditolak' }
		}
	]}
/>
<Records
	items={data.data}
	empty="Tidak ada bukti yang perlu diperiksa"
	row={(proof: Item) => ({
		title: `Bukti #${proof.id} · pembayaran #${proof.payment_id}`,
		lines: [
			formatWib(proof.created_at),
			proof.note,
			proof.decision ? `Keputusan: ${proof.decision}` : 'Menunggu keputusan'
		],
		file: [['Lihat bukti', proof.file_id]]
	})}
>
	{#snippet actions(proof: Item)}
		{#if !proof.decision}
			<ManualConfirm paymentId={proof.payment_id} />
			<Fold title="Tolak bukti">
				<form method="post" action="?/reject" {@attach enhance(busy)} class="flex flex-col gap-3">
					<input type="hidden" name="proof_id" value={proof.id} />
					<Field
						id="reason-{proof.id}"
						name="reason"
						label="Alasan (dikirim ke pembeli)"
						minlength={3}
						maxlength={500}
						required
					/>
					<Button type="submit" variant="destructive" class="min-h-11 self-start px-5">
						Tolak bukti ini
					</Button>
				</form>
			</Fold>
		{/if}
	{/snippet}
</Records>
<Pagination meta={data.meta} />
