<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { resolve } from '$app/paths';
	import { ArrowLeft, Download } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const agreement = $derived(data.agreement);
	const when = (iso: string | null) => (iso ? formatWib(iso) : 'belum');
</script>

<PageHeader
	title="Perjanjian versi {agreement.version}"
	description="Terbit {formatWib(agreement.published_at)}"
	noindex
>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/perjanjian')}>
			<ArrowLeft aria-hidden="true" /> Semua versi
		</Button>
	{/snippet}
</PageHeader>

<details class="mb-4 rounded-2xl border bg-card px-3 py-1 shadow-sm sm:px-5 sm:py-2">
	<summary class="cursor-pointer py-2.5 font-bold">Baca isi perjanjian</summary>
	<div
		class="mt-3 flex flex-col gap-3 text-sm break-words [&_h1]:text-lg [&_h1]:font-bold [&_h2]:font-bold [&_h3]:font-semibold [&_ol]:list-decimal [&_ol]:pl-5"
	>
		<!-- eslint-disable-next-line svelte/no-at-html-tags -- operator's template, escaped by the API -->
		{@html agreement.content_html}
	</div>
	<p class="mt-3 text-xs break-all text-muted-foreground">SHA-256: {agreement.sha256}</p>
</details>

<h2 class="mb-3 text-lg font-bold">Mitra penanda tangan</h2>
<div class="mb-3"><FormMessage message={form?.success} success /></div>

{#if agreement.businesses.length}
	<ul class="grid grid-cols-1 gap-2 xl:grid-cols-2 xl:items-start">
		{#each agreement.businesses as partner (partner.business_id)}
			<li class="flex min-w-0 flex-col gap-2 rounded-2xl border bg-card p-3 shadow-sm">
				<p class="flex flex-wrap items-center gap-2 font-semibold">
					<a
						class="text-primary underline"
						href={resolve('/admin/usaha/[id]', { id: String(partner.business_id) })}
					>
						{partner.name ?? `Usaha #${partner.business_id}`}
					</a>
					<StatusBadge kind="business" value={partner.status} />
				</p>
				<p class="text-sm text-muted-foreground">
					Mitra: {when(partner.seller_signed_at)} · Forbis: {when(partner.forbis_signed_at)}
				</p>
				{#if partner.document_file_id}
					<a
						class="inline-flex min-h-11 items-center gap-1 self-start font-semibold text-primary underline"
						href={resolve('/berkas/[id]', { id: String(partner.document_file_id) })}
						data-sveltekit-reload
					>
						<Download class="size-4" aria-hidden="true" /> Unduh dokumen bermeterai
					</a>
				{/if}
				{#if partner.seller_signed_at && partner.forbis_signed_at}
					<ActionForm
						id="document-{partner.business_id}"
						action="?/document"
						title={partner.document_file_id
							? 'Ganti dokumen bermeterai'
							: 'Unggah dokumen bermeterai'}
						submit="Unggah"
						multipart
						{form}
					>
						{#snippet children(state: AdminForm)}
							<input type="hidden" name="business_id" value={partner.business_id} />
							<Field
								id="document-{partner.business_id}-file"
								name="document"
								label="PDF ber-e-Meterai"
								type="file"
								accept="application/pdf"
								required
								error={state.errors?.file ?? state.errors?.file_id}
							/>
						{/snippet}
					</ActionForm>
				{/if}
			</li>
		{/each}
	</ul>
{:else}
	<Empty title="Belum ada yang menandatangani" mascot="ustadz-point" />
{/if}
