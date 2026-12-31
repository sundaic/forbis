<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { ArrowLeft, Package } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import Facts from '#lib/components/admin/Facts.svelte';
	import ReasonField from '#lib/components/admin/ReasonField.svelte';
	import { Badge } from '#lib/components/ui/badge/index.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatRupiah, formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const product = $derived(data.product);
	const verify = $derived(!product.halal_verified_at);
	import Section from '#lib/components/admin/Section.svelte';
</script>

<PageHeader title={product.name} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/produk')}>
			<ArrowLeft aria-hidden="true" /> Daftar produk
		</Button>
	{/snippet}
</PageHeader>

<div class="mb-4 flex flex-wrap items-center gap-2">
	<StatusBadge kind="product" value={product.status} />
	{#if product.taken_down_at}<Badge variant="destructive">Diturunkan</Badge>{/if}
	{#if product.deleted_at}<Badge variant="destructive">Dihapus penjual</Badge>{/if}
</div>
<div class="mb-4"><FormMessage message={form?.success} success /></div>

<div class="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_22rem] xl:items-start">
	<Section title="Detail produk" icon={Package}>
		{#if product.images?.length}
			<ul class="mb-4 flex gap-3 overflow-x-auto">
				{#each product.images as image, index (image.id)}
					{#if image.url}
						<li class="shrink-0">
							<img
								src={image.url}
								alt="Foto {index + 1} {product.name}"
								class="size-32 rounded-xl border object-cover sm:size-40"
							/>
						</li>
					{/if}
				{/each}
			</ul>
		{/if}
		<Facts
			items={[
				['Harga', `${product.price_is_from ? 'mulai ' : ''}${formatRupiah(product.price)}`],
				['Jenis', product.kind === 'jasa' ? 'Jasa' : 'Produk'],
				['Asal', product.origin],
				['Ketersediaan', product.available ? 'Tersedia' : 'Habis'],
				['No. registrasi', product.registration_no],
				['Sertifikat halal', product.halal_cert_no],
				['Halal terverifikasi', product.halal_verified_at && formatWib(product.halal_verified_at)],
				['Dibuat', formatWib(product.created_at)],
				['Diturunkan', product.taken_down_at && formatWib(product.taken_down_at)],
				['Alasan diturunkan', product.taken_down_reason],
				['Deskripsi', product.description]
			]}
		/>
		<p class="mt-4">
			Penjual:
			<a
				class="font-semibold text-primary underline"
				href={resolve('/admin/usaha/[id]', { id: String(product.business.id) })}
			>
				{product.business.name ?? `Usaha #${product.business.id}`}
			</a>
			<StatusBadge kind="business" value={product.business.status} />
		</p>
	</Section>

	<aside
		aria-label="Tindakan"
		class="flex min-w-0 flex-col gap-2 xl:sticky xl:top-28 xl:max-h-[calc(100dvh-8rem)] xl:overflow-y-auto"
	>
		<h2 class="text-lg font-bold">Tindakan</h2>
		{#if product.taken_down_at}
			<ActionForm
				id="restore"
				action="?/restore"
				title="Pulihkan produk"
				description="Produk tampil lagi sesuai statusnya."
				{form}
			/>
		{:else}
			<ActionForm
				id="takedown"
				action="?/takedown"
				title="Turunkan produk"
				description="Produk hilang dari katalog sampai dipulihkan."
				danger
				{form}
			>
				{#snippet children(state: AdminForm)}
					<ReasonField prefix="takedown" {state} hint="Terlihat oleh penjual." />
				{/snippet}
			</ActionForm>
		{/if}
		{#if product.halal_cert_no}
			<ActionForm
				id="halal"
				action="?/halal"
				title={verify ? 'Verifikasi sertifikat halal' : 'Cabut verifikasi halal'}
				submit={verify ? 'Tandai sah' : 'Cabut verifikasi'}
				description="Nomor sertifikat: {product.halal_cert_no}"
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
		{/if}
	</aside>
</div>
