<script lang="ts">
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import { ACCOUNTS } from '#lib/components/admin-money/accounts.js';
	import Fold from '#lib/components/admin-money/Fold.svelte';
	import LedgerList from '#lib/components/admin-money/LedgerList.svelte';
	import Notices from '#lib/components/admin-money/Notices.svelte';
	import Field from '#lib/components/Field.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';

	let { data, form }: PageProps = $props();

	const values = $derived(form && 'values' in form ? form.values : undefined);
</script>

<PageHeader title="Koreksi" description="Perbaiki selisih dengan catatan baru." noindex />
<Notices {form} />

<div class="mb-4">
	<Fold title="Buat koreksi" open={!!values}>
		<form
			method="post"
			action="?/adjust"
			{@attach enhance(busy)}
			class="grid grid-cols-1 gap-3 sm:grid-cols-2"
		>
			<Field
				name="account"
				label="Akun"
				required
				value={values?.account}
				options={Object.entries(ACCOUNTS).map(([value, label]) => ({ value, label }))}
			/>
			<Field
				name="business_id"
				label="ID usaha (hanya akun penjual)"
				type="number"
				min="1"
				value={values?.business_id}
			/>
			<Field
				name="amount"
				label="Nominal (Rp)"
				hint="Pakai tanda minus untuk mengurangi."
				type="number"
				value={values?.amount}
				required
			/>
			<Field
				name="reference"
				label="Referensi unik"
				hint="Huruf, angka, titik, garis."
				pattern="[A-Za-z0-9._\/\-]{'{3,100}'}"
				value={values?.reference}
				required
			/>
			<Field
				name="note"
				label="Keterangan"
				minlength={3}
				maxlength={300}
				value={values?.note}
				required
			/>
			<Button type="submit" class="min-h-11 justify-self-start px-5">Lanjut periksa</Button>
		</form>
	</Fold>
</div>

<LedgerList page={data} empty="Belum ada koreksi" />
