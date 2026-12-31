<!-- Filters live in the address, so they survive paging and can be shared. -->
<script lang="ts">
	import { page } from '$app/state';
	import { Search } from '@lucide/svelte';
	import { Button } from '#lib/components/ui/button/index.js';

	let {
		search,
		selects = [],
		inputs = []
	}: {
		/** Label of the free text search; leave out when the list has none. */
		search?: string;
		selects?: readonly {
			name: string;
			label: string;
			options: readonly { value: string; label: string }[];
		}[];
		inputs?: readonly { name: string; label: string; type: 'date' | 'number' | 'text' }[];
	} = $props();

	const control =
		'min-h-11 w-full rounded-lg border border-input bg-card px-3 text-base outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/30';
	const value = (name: string) => page.url.searchParams.get(name) ?? '';
</script>

<form method="get" class="mb-4 flex flex-wrap items-end gap-3">
	{#if search}
		<label class="flex min-w-0 flex-[2_1_14rem] flex-col gap-1 text-sm font-semibold">
			{search}
			<input type="search" name="q" value={value('q')} maxlength="100" class={control} />
		</label>
	{/if}
	{#each selects as select (select.name)}
		<label class="flex min-w-0 flex-[1_1_10rem] flex-col gap-1 text-sm font-semibold">
			{select.label}
			<select name={select.name} class={control}>
				<option value="">Semua</option>
				{#each select.options as option (option.value)}
					<option value={option.value} selected={option.value === value(select.name)}>
						{option.label}
					</option>
				{/each}
			</select>
		</label>
	{/each}
	{#each inputs as input (input.name)}
		<label class="flex min-w-0 flex-[1_1_10rem] flex-col gap-1 text-sm font-semibold">
			{input.label}
			<input type={input.type} name={input.name} value={value(input.name)} class={control} />
		</label>
	{/each}
	<Button type="submit" variant="outline" class="min-h-11 px-4">
		<Search aria-hidden="true" /> Terapkan
	</Button>
</form>
