<script lang="ts">
	import type { AdminBusinessOut, CategoryOut } from '#lib/api/index.js';
	import Field from '#lib/components/Field.svelte';
	import ActionForm from './ActionForm.svelte';
	import Countersign from './Countersign.svelte';
	import ReasonField from './ReasonField.svelte';
	import ReviewActions from './ReviewActions.svelte';
	import type { AdminForm } from './types.js';

	let {
		business,
		categories,
		role,
		adminName,
		form
	}: {
		business: AdminBusinessOut;
		categories: CategoryOut[];
		role: string;
		adminName: string;
		form: AdminForm | null;
	} = $props();

	const status = $derived(business.status);
	const superadmin = $derived(role === 'superadmin');
	const live = $derived(status === 'aktif' || status === 'ditangguhkan');

	// The newest version the partner has signed and Forbis has not; the API rejects old ones.
	const unsigned = $derived.by(() => {
		const signed = business.signatures.filter((s) => s.party === 'seller').map((s) => s.version_id);
		if (!signed.length) return undefined;
		const latest = Math.max(...signed);
		const countersigned = business.signatures.some(
			(s) => s.party === 'forbis' && s.version_id === latest
		);
		return countersigned ? undefined : latest;
	});
</script>

<div class="flex flex-col gap-3">
	{#if status === 'menunggu_review'}
		<ReviewActions {form} />
	{/if}
	{#if superadmin && (status === 'menunggu_ttd' || live)}
		{#if unsigned}
			<Countersign versionId={unsigned} name={adminName} {form} />
		{:else if status === 'menunggu_ttd'}
			<p class="rounded-2xl border border-dashed bg-card p-4 text-sm text-muted-foreground">
				Menunggu mitra menandatangani perjanjian. Tanda tangan Forbis menyusul setelahnya.
			</p>
		{/if}
	{/if}
	{#if business.nib && !business.nib_verified_at}
		<ActionForm
			id="nib"
			action="?/nib"
			title="Verifikasi NIB"
			submit="Tandai NIB sah"
			description="Pastikan NIB {business.nib} sudah kamu cek di OSS."
			{form}
		/>
	{/if}
	{#if business.halal_cert_no}
		{@render halal(!business.halal_verified_at)}
	{/if}
	<ActionForm
		id="correct"
		action="?/correct"
		title="Koreksi data usaha"
		submit="Simpan koreksi"
		{form}
	>
		{#snippet children(state: AdminForm)}
			<Field
				id="correct-name"
				name="name"
				label="Nama usaha"
				minlength={2}
				maxlength={100}
				value={state.values?.name ?? business.name ?? ''}
				error={state.errors?.name}
			/>
			<Field
				id="correct-category"
				name="category_id"
				label="Kategori"
				value={state.values?.category_id ?? String(business.category_id ?? '')}
				options={[
					{ value: '', label: 'Tidak diubah' },
					...categories.map((c) => ({ value: String(c.id), label: c.name }))
				]}
				error={state.errors?.category_id}
			/>
			<Field
				id="correct-description"
				name="description"
				label="Deskripsi"
				multiline
				minlength={10}
				maxlength={2000}
				value={state.values?.description ?? business.description ?? ''}
				error={state.errors?.description}
			/>
			<ReasonField prefix="correct" {state} />
		{/snippet}
	</ActionForm>
	{#if live}
		<ActionForm
			id="correctIdentity"
			action="?/correctIdentity"
			title="Perbaiki data identitas"
			submit="Simpan perbaikan"
			description="Isi hanya yang salah. Yang kosong tidak diubah."
			{form}
		>
			{#snippet children(state: AdminForm)}
				<Field
					name="legal_name"
					label="Nama sesuai KTP"
					maxlength={100}
					value={state.values?.legal_name ?? ''}
					error={state.errors?.legal_name}
				/>
				<Field
					name="nik"
					label="NIK"
					inputmode="numeric"
					pattern={'[0-9]{16}'}
					maxlength={16}
					hint="16 angka."
					value={state.values?.nik ?? ''}
					error={state.errors?.nik}
				/>
				<Field
					name="birth_place"
					label="Tempat lahir"
					maxlength={100}
					value={state.values?.birth_place ?? ''}
					error={state.errors?.birth_place}
				/>
				<Field
					name="birth_date"
					label="Tanggal lahir"
					type="date"
					value={state.values?.birth_date ?? ''}
					error={state.errors?.birth_date}
				/>
				<Field
					name="address"
					label="Alamat"
					multiline
					maxlength={500}
					value={state.values?.address ?? ''}
					error={state.errors?.address}
				/>
				<ReasonField prefix="correctIdentity" {state} />
			{/snippet}
		</ActionForm>
	{/if}
	{#if status === 'aktif'}
		<ActionForm
			id="suspend"
			action="?/suspend"
			title="Tangguhkan usaha"
			description="Produk disembunyikan dan usaha tidak bisa menerima pesanan."
			danger
			{form}
		>
			{#snippet children(state: AdminForm)}<ReasonField prefix="suspend" {state} />{/snippet}
		</ActionForm>
	{:else if status === 'ditangguhkan' && !business.termination_requested_at}
		<ActionForm id="unsuspend" action="?/unsuspend" title="Cabut penangguhan" {form}>
			{#snippet children(state: AdminForm)}<ReasonField prefix="unsuspend" {state} />{/snippet}
		</ActionForm>
	{/if}
	{#if superadmin && live && !business.termination_requested_at}
		<ActionForm
			id="terminate"
			action="?/terminate"
			title="Akhiri kemitraan"
			description="Tidak bisa dibatalkan. Berlaku setelah pesanan, komplain, dan saldo tuntas."
			danger
			{form}
		>
			{#snippet children(state: AdminForm)}<ReasonField prefix="terminate" {state} />{/snippet}
		</ActionForm>
	{/if}
</div>

{#snippet halal(verify: boolean)}
	<ActionForm
		id="halal"
		action="?/halal"
		title={verify ? 'Verifikasi sertifikat halal' : 'Cabut verifikasi halal'}
		submit={verify ? 'Tandai sah' : 'Cabut verifikasi'}
		description="Nomor sertifikat: {business.halal_cert_no}"
		danger={!verify}
		{form}
	>
		{#snippet children(state: AdminForm)}
			<input type="hidden" name="verified" value={String(verify)} />
			<Field
				id="halal-reason"
				name="reason"
				label="Catatan"
				multiline
				rows={2}
				maxlength={500}
				value={state.values?.reason ?? ''}
				error={state.errors?.reason}
			/>
		{/snippet}
	</ActionForm>
{/snippet}
