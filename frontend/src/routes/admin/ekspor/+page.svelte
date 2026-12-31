<script lang="ts">
	import { Download } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
</script>

<PageHeader title="Ekspor" description="Unduh data keuangan sebagai CSV." noindex />

<section class="max-w-xl rounded-2xl border bg-card p-4 sm:p-6">
	<!-- A file download, so the client router must stay out of it. -->
	<form
		method="get"
		action="/admin/ekspor/unduh"
		data-sveltekit-reload
		class="grid grid-cols-1 gap-3 sm:grid-cols-2"
	>
		<div class="sm:col-span-2">
			<Field
				name="dataset"
				label="Data"
				required
				options={[
					{ value: 'ledger', label: 'Buku besar' },
					{ value: 'payouts', label: 'Pencairan' },
					{ value: 'orders', label: 'Pesanan' }
				]}
			/>
		</div>
		<Field name="from" label="Dari tanggal" type="date" />
		<Field name="to" label="Sampai tanggal" type="date" />
		<Button type="submit" class="min-h-11 justify-self-start px-5">
			<Download aria-hidden="true" /> Unduh CSV
		</Button>
	</form>
</section>
