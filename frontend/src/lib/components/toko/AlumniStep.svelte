<script lang="ts">
	import type { AlumniOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import type { FormState } from '#lib/forms.js';

	let { saved, form }: { saved: AlumniOut | undefined; form: FormState | null } = $props();

	const value = (name: keyof AlumniOut) => form?.values?.[name] ?? saved?.[name] ?? '';
</script>

<Field
	name="pesantren"
	label="Nama pesantren"
	value={value('pesantren')}
	error={form?.errors?.pesantren}
	required
	maxlength={150}
/>
<Field
	name="batch_year"
	label="Tahun angkatan"
	type="number"
	min="1950"
	max={new Date().getFullYear()}
	value={value('batch_year')}
	error={form?.errors?.batch_year}
	required
/>
<Field
	name="reference_name"
	label="Nama pemberi rujukan"
	hint="Ustaz, pengurus, atau teman seangkatan yang bisa kami hubungi."
	value={value('reference_name')}
	error={form?.errors?.reference_name}
	required
	maxlength={100}
/>
<Field
	name="reference_phone"
	label="Nomor telepon pemberi rujukan"
	type="tel"
	inputmode="tel"
	value={value('reference_phone')}
	error={form?.errors?.reference_phone}
	required
/>
