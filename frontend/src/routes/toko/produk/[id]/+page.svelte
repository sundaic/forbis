<script lang="ts">
	import type { PageProps } from './$types';
	import { ArrowLeft, ExternalLink } from '@lucide/svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import ProductForm from '#lib/components/toko/ProductForm.svelte';
	import ProductImages from '#lib/components/toko/ProductImages.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let { data, form }: PageProps = $props();

	const product = $derived(data.product);
	const failure = $derived(form && 'message' in form ? form : null);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<Button variant="ghost" href="/toko/produk" class="mb-2">
	<ArrowLeft class="size-4" aria-hidden="true" />Semua produk
</Button>
<PageHeader
	title={product ? product.name : 'Tambah produk'}
	mascot={product ? undefined : 'santriwati-point'}
	noindex
>
	{#snippet actions()}
		{#if product?.status === 'aktif' && !product.taken_down_at}
			<Button variant="outline" href={`/produk/${product.slug}`}>
				<ExternalLink class="size-4" aria-hidden="true" />Lihat di katalog
			</Button>
		{/if}
	{/snippet}
</PageHeader>

<div class="mx-auto flex max-w-2xl flex-col gap-4">
	<FormMessage success message={form && 'success' in form ? form.success : data.notice} />
	<FormMessage
		message={failure?.message ??
			(data.photoFailed ? 'Foto belum tersimpan. Unggah lagi di bawah.' : null)}
	/>
	{#if product?.taken_down_at}
		<FormMessage message={`Diturunkan admin: ${product.taken_down_reason}`} />
	{/if}
	{#if product}
		<ProductImages images={product.images ?? []} error={failure?.errors?.file} />
	{/if}
	{#key product?.id}
		<ProductForm {product} categories={data.categories} form={failure} />
	{/key}
</div>
