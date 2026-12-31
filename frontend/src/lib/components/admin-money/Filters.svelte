<!-- List filters kept in the URL: a plain GET form. -->
<script lang="ts">
	import { page } from '$app/state';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let {
		fields
	}: {
		fields: {
			name: string;
			label: string;
			type?: 'date' | 'number' | 'search';
			options?: Record<string, string>;
		}[];
	} = $props();

	const value = (name: string) => page.url.searchParams.get(name) ?? '';
	const active = $derived(fields.some((field) => value(field.name)));
</script>

<details class="mb-4 rounded-2xl border bg-card px-4" open={active}>
	<summary class="min-h-11 cursor-pointer py-2.5 font-semibold">
		Filter{active ? ' (aktif)' : ''}
	</summary>
	<form method="get" class="grid grid-cols-1 gap-3 pb-4 sm:grid-cols-2 xl:grid-cols-4">
		{#each fields as field (field.name)}
			<Field
				name={field.name}
				label={field.label}
				type={field.type}
				value={value(field.name)}
				options={field.options && [
					{ value: '', label: 'Semua' },
					...Object.entries(field.options).map(([value, label]) => ({ value, label }))
				]}
			/>
		{/each}
		<div class="flex items-end gap-2">
			<Button type="submit" class="min-h-11 px-5">Terapkan</Button>
			{#if active}
				<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- same page, no filters -->
				<a href={page.url.pathname} class="inline-flex min-h-11 items-center px-3 underline">
					Hapus
				</a>
			{/if}
		</div>
	</form>
</details>
