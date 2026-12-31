<!-- Store profile fields shared by the registration wizard and the settings page. -->
<script lang="ts">
	import type { CategoryOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';

	interface Profile {
		name?: string | null;
		category_id?: number | string | null;
		description?: string | null;
		city?: string | null;
		whatsapp?: string | null;
		nib?: string | null;
		halal_cert_no?: string | null;
		logo_url?: string | null;
		logo_file_id?: number | string | null;
	}

	let {
		values,
		errors = {},
		categories
	}: { values: Profile; errors?: Record<string, string>; categories: CategoryOut[] } = $props();

	const options = $derived([
		{ value: '', label: 'Pilih kategori' },
		...categories.map((c) => ({ value: String(c.id), label: c.name }))
	]);
</script>

<Field
	name="name"
	label="Nama usaha"
	value={values.name ?? ''}
	error={errors.name}
	required
	maxlength={100}
/>
<Field
	name="category_id"
	label="Kategori usaha"
	{options}
	value={String(values.category_id ?? '')}
	error={errors.category_id}
	required
/>
<Field
	name="description"
	label="Cerita singkat usaha"
	multiline
	value={values.description ?? ''}
	error={errors.description}
	hint="Minimal 10 karakter. Apa yang kamu jual dan apa keunggulannya?"
	required
	minlength={10}
	maxlength={2000}
/>
<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
	<Field
		name="city"
		label="Kota / kabupaten"
		value={values.city ?? ''}
		error={errors.city}
		required
		maxlength={100}
	/>
	<Field
		name="whatsapp"
		label="Nomor WhatsApp"
		type="tel"
		inputmode="tel"
		autocomplete="tel"
		placeholder="081234567890"
		value={values.whatsapp ?? ''}
		error={errors.whatsapp}
		required
	/>
	<Field
		name="nib"
		label="NIB"
		inputmode="numeric"
		pattern={'[0-9]{13}'}
		maxlength={13}
		hint="13 digit. Bisa dilengkapi menyusul."
		value={values.nib ?? ''}
		error={errors.nib}
	/>
	<Field
		name="halal_cert_no"
		label="Nomor sertifikat halal"
		value={values.halal_cert_no ?? ''}
		error={errors.halal_cert_no}
		minlength={5}
		maxlength={60}
	/>
</div>
<div class="flex items-center gap-3">
	{#if values.logo_url}
		<img
			src={values.logo_url}
			alt="Logo saat ini"
			width="64"
			height="64"
			class="size-16 rounded-xl border object-cover"
		/>
	{/if}
	<div class="min-w-0 flex-1">
		<Field
			name="logo"
			label="Logo usaha"
			type="file"
			accept="image/jpeg,image/png,image/webp"
			hint="JPG, PNG, atau WebP, maksimal 5 MB."
			error={errors.logo_file_id ?? errors.file}
		/>
	</div>
</div>
<input type="hidden" name="logo_file_id" value={values.logo_file_id ?? ''} />
