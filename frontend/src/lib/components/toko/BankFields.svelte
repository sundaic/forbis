<script lang="ts">
	import Field from '#lib/components/Field.svelte';

	let {
		values,
		errors = {}
	}: {
		values: {
			bank_name?: string | null;
			bank_account?: string | null;
			bank_holder?: string | null;
		};
		errors?: Record<string, string>;
	} = $props();
</script>

<Field
	name="bank_name"
	label="Nama bank"
	placeholder="BSI, BCA, BRI, ..."
	value={values.bank_name ?? ''}
	error={errors.bank_name}
	required
	maxlength={60}
/>
<Field
	name="bank_account"
	label="Nomor rekening"
	inputmode="numeric"
	pattern={'[0-9]{5,30}'}
	value={values.bank_account ?? ''}
	error={errors.bank_account}
	required
	maxlength={30}
/>
<Field
	name="bank_holder"
	label="Nama pemilik rekening"
	hint="Sebaiknya sama dengan nama di KTP."
	value={values.bank_holder ?? ''}
	error={errors.bank_holder}
	required
	maxlength={100}
/>
