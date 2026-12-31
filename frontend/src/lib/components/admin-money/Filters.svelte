<!--
  List filters kept in the URL: a plain GET form, the same on every admin list.
  Search stays visible; the rest folds away so results start high on a phone.
-->
<script lang="ts">
	import { page } from '$app/state';
	import { Search, SlidersHorizontal } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	type Item = {
		name: string;
		label: string;
		type?: 'date' | 'number' | 'search' | 'text';
		options?: Record<string, string>;
	};

	let { fields }: { fields: Item[] } = $props();

	const value = (name: string) => page.url.searchParams.get(name) ?? '';
	const search = $derived(fields.find((field) => field.type === 'search'));
	const others = $derived(fields.filter((field) => field !== search));
	const count = $derived(others.filter((field) => value(field.name)).length);
	const active = $derived(fields.some((field) => value(field.name)));
</script>

<form method="get" class="mb-3 rounded-2xl border bg-card p-2 shadow-sm sm:mb-4 sm:p-3">
	{#if search}
		<div class="flex items-end gap-2">
			<div class="min-w-0 flex-1">
				<Field
					id="filter-{search.name}"
					name={search.name}
					label={search.label}
					type="search"
					maxlength={100}
					optional={false}
					value={value(search.name)}
				/>
			</div>
			<Button type="submit" class="min-h-11 px-3 sm:px-5">
				<Search aria-hidden="true" />
				<span class="sr-only sm:not-sr-only">Terapkan</span>
			</Button>
		</div>
	{/if}
	{#if others.length}
		<details class={[search && 'mt-1']} open={count > 0}>
			<summary
				class="flex min-h-10 cursor-pointer list-none items-center gap-2 rounded-lg px-1 text-sm font-semibold [&::-webkit-details-marker]:hidden"
			>
				<SlidersHorizontal class="size-4 text-primary" aria-hidden="true" />
				Filter
				{#if count}
					<span class="rounded-full bg-primary px-2 text-xs text-primary-foreground">
						{count} aktif
					</span>
				{/if}
			</summary>
			<div class="grid grid-cols-1 gap-3 pt-1 pb-1 sm:grid-cols-2 xl:grid-cols-4">
				{#each others as field (field.name)}
					<Field
						id="filter-{field.name}"
						name={field.name}
						label={field.label}
						type={field.type}
						optional={false}
						value={value(field.name)}
						options={field.options && [
							{ value: '', label: 'Semua' },
							...Object.entries(field.options).map(([value, label]) => ({ value, label }))
						]}
					/>
				{/each}
				{#if !search}
					<div class="flex items-end">
						<Button type="submit" class="min-h-11 px-5">Terapkan</Button>
					</div>
				{/if}
			</div>
		</details>
	{/if}
	{#if active}
		<!-- eslint-disable svelte/no-navigation-without-resolve -- same page, no filters -->
		<a
			href={page.url.pathname}
			class="inline-flex min-h-9 items-center px-1 text-sm font-semibold text-primary underline"
		>
			Hapus filter
		</a>
		<!-- eslint-enable svelte/no-navigation-without-resolve -->
	{/if}
</form>
