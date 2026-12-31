<script lang="ts">
	import type { IdentityOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import type { FormState } from '#lib/forms.js';

	let { saved, form }: { saved: IdentityOut | undefined; form: FormState | null } = $props();

	const value = (name: 'legal_name' | 'birth_place' | 'birth_date' | 'address') =>
		form?.values?.[name] ?? saved?.[name] ?? '';
	const uploads = [
		{ input: 'ktp', field: 'ktp_file_id' as const, label: 'Foto KTP' },
		{ input: 'selfie', field: 'selfie_file_id' as const, label: 'Swafoto sambil memegang KTP' }
	];
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<Field
	name="legal_name"
	label="Nama lengkap sesuai KTP"
	autocomplete="name"
	value={value('legal_name')}
	error={form?.errors?.legal_name}
	required
	maxlength={100}
/>
<Field
	name="nik"
	label="NIK"
	inputmode="numeric"
	pattern={'[0-9]{16}'}
	maxlength={16}
	hint={saved?.nik_masked
		? `Tersimpan: ${saved.nik_masked}. Ketik ulang NIK bila mengubah data di langkah ini.`
		: '16 digit. Disimpan terenkripsi.'}
	value={form?.values?.nik ?? ''}
	error={form?.errors?.nik}
	required
/>
<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
	<Field
		name="birth_place"
		label="Tempat lahir"
		value={value('birth_place')}
		error={form?.errors?.birth_place}
		required
		maxlength={100}
	/>
	<Field
		name="birth_date"
		label="Tanggal lahir"
		type="date"
		value={value('birth_date')}
		error={form?.errors?.birth_date}
		required
	/>
</div>
<Field
	name="address"
	label="Alamat lengkap"
	multiline
	rows={3}
	value={value('address')}
	error={form?.errors?.address}
	required
	minlength={10}
	maxlength={500}
/>
{#each uploads as item (item.input)}
	{const stored = $derived(form?.values?.[item.field] ?? saved?.[item.field])}
	<div class="flex flex-col gap-1">
		<Field
			name={item.input}
			label={item.label}
			type="file"
			accept="image/jpeg,image/png,image/webp"
			hint={stored
				? 'Sudah terunggah. Pilih berkas hanya bila ingin mengganti.'
				: 'JPG, PNG, atau WebP, maksimal 5 MB.'}
			error={form?.errors?.[item.field] && 'Pilih foto dulu.'}
			required={!stored}
		/>
		<input type="hidden" name={item.field} value={stored ?? ''} />
		{#if stored}
			<a
				href={`/berkas/${stored}`}
				target="_blank"
				rel="noopener"
				class="inline-flex min-h-11 items-center self-start text-sm font-semibold text-primary underline"
			>
				Lihat {item.label.replace(/^./, (first) => first.toLowerCase())}
			</a>
		{/if}
	</div>
{/each}
