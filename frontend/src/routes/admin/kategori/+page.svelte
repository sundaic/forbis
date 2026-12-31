<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';

	let { data, form }: PageProps = $props();
</script>

<PageHeader title="Kategori" description="Dipakai untuk menyaring katalog." noindex />

<div class="mb-4 flex flex-col gap-3">
	<!-- Removing a category removes its own form, so failures are repeated up here. -->
	<FormMessage message={form?.success ?? form?.message} success={Boolean(form?.success)} />
	<ActionForm
		id="create"
		action="?/create"
		title="Tambah kategori"
		submit="Tambah"
		open={!data.categories.length}
		{form}
	>
		{#snippet children(state: AdminForm)}
			<Field
				id="create-name"
				name="name"
				label="Nama kategori"
				required
				minlength={2}
				maxlength={60}
				value={state.success ? '' : (state.values?.name ?? '')}
				error={state.errors?.name}
			/>
		{/snippet}
	</ActionForm>
</div>

{#if data.categories.length}
	<ul class="grid grid-cols-1 gap-2 lg:grid-cols-2">
		{#each data.categories as category (category.id)}
			<li
				class="flex min-w-0 flex-col gap-2 rounded-2xl border border-l-4 border-l-primary/60 bg-card p-3 shadow-sm"
			>
				<p class="font-semibold break-words">{category.name}</p>
				<ActionForm
					id="rename-{category.id}"
					action="?/rename"
					title="Ubah nama"
					submit="Simpan"
					{form}
				>
					{#snippet children(state: AdminForm)}
						<input type="hidden" name="category_id" value={category.id} />
						<Field
							id="rename-{category.id}-name"
							name="name"
							label="Nama baru"
							required
							minlength={2}
							maxlength={60}
							value={state.values?.name ?? category.name}
							error={state.errors?.name}
						/>
					{/snippet}
				</ActionForm>
				<ActionForm
					id="remove-{category.id}"
					action="?/remove"
					title="Hapus"
					submit="Ya, hapus kategori"
					description="Hanya bisa bila tidak dipakai produk atau usaha mana pun."
					danger
					{form}
				>
					<input type="hidden" name="category_id" value={category.id} />
				</ActionForm>
			</li>
		{/each}
	</ul>
{:else}
	<Empty
		title="Belum ada kategori"
		description="Tambahkan yang pertama di atas."
		mascot="santriwati-wave"
	/>
{/if}
