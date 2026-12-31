<script lang="ts">
	import { enhance } from '$app/forms';
	import type { CategoryOut, MyProductOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';

	let {
		product,
		categories,
		form
	}: { product: MyProductOut | null; categories: CategoryOut[]; form: FormState | null } = $props();

	const errors = $derived(form?.errors ?? {});
	type TextField = Exclude<keyof MyProductOut, 'images'>;
	const value = (name: TextField, fallback = '') =>
		form?.values?.[name] ?? String(product?.[name] ?? fallback);
	const checked = (name: 'available' | 'price_is_from', fallback: boolean) =>
		form?.values ? name in form.values : (product?.[name] ?? fallback);

	const categoryOptions = $derived([
		{ value: '', label: 'Pilih kategori' },
		...categories.map((c) => ({ value: String(c.id), label: c.name }))
	]);
</script>

<form
	method="POST"
	action="?/save"
	enctype="multipart/form-data"
	{@attach enhance(busy)}
	class="flex flex-col gap-4 rounded-2xl border bg-card p-4 shadow-sm shadow-primary/5 sm:rounded-3xl sm:p-6"
>
	<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
		<Field
			name="kind"
			label="Jenis"
			options={[
				{ value: 'produk', label: 'Produk' },
				{ value: 'jasa', label: 'Jasa' }
			]}
			value={value('kind', 'produk')}
			error={errors.kind}
			required
		/>
		<Field
			name="category_id"
			label="Kategori"
			options={categoryOptions}
			value={value('category_id')}
			error={errors.category_id}
			required
		/>
	</div>
	<Field
		name="name"
		label="Nama produk"
		value={value('name')}
		error={errors.name}
		required
		minlength={2}
		maxlength={120}
	/>
	<Field
		name="price"
		label="Harga (Rp)"
		inputmode="numeric"
		pattern="[0-9.]+"
		value={value('price')}
		error={errors.price}
		required
	/>
	<label class="flex min-h-11 items-center gap-3 text-sm">
		<input
			type="checkbox"
			name="price_is_from"
			checked={checked('price_is_from', false)}
			class="size-5 accent-primary"
		/>
		Ini harga "mulai dari" (harga pasti saat penawaran)
	</label>
	<Field
		name="description"
		label="Deskripsi"
		multiline
		rows={5}
		value={value('description')}
		error={errors.description}
		maxlength={5000}
	/>

	{#if !product}
		<Field
			name="photo"
			label="Foto sampul"
			type="file"
			accept="image/jpeg,image/png,image/webp"
			hint="Foto lain bisa ditambahkan setelah disimpan."
			error={errors.file}
		/>
	{/if}

	<details class="rounded-xl border px-3">
		<summary class="cursor-pointer py-3 text-sm font-semibold">Info tambahan</summary>
		<div class="mt-2 mb-3 flex flex-col gap-4">
			<Field
				name="origin"
				label="Asal barang"
				value={value('origin', 'Dalam negeri')}
				error={errors.origin}
				maxlength={100}
			/>
			<Field
				name="registration_no"
				label="Nomor izin edar (PIRT/BPOM)"
				value={value('registration_no')}
				error={errors.registration_no}
				maxlength={60}
			/>
			<Field
				name="halal_cert_no"
				label="Nomor sertifikat halal"
				value={value('halal_cert_no')}
				error={errors.halal_cert_no}
				maxlength={60}
			/>
		</div>
	</details>

	<Field
		name="status"
		label="Status"
		options={[
			{ value: 'aktif', label: 'Aktif — tampil di katalog' },
			{ value: 'draf', label: 'Draf — belum tampil' },
			{ value: 'nonaktif', label: 'Nonaktif — disembunyikan' }
		]}
		value={value('status', 'aktif')}
		error={errors.status}
		required
	/>
	<label class="flex min-h-11 items-center gap-3 text-sm">
		<input
			type="checkbox"
			name="available"
			checked={checked('available', true)}
			class="size-5 accent-primary"
		/>
		Stok tersedia
	</label>
	<Button type="submit" size="lg">Simpan produk</Button>
</form>
