<!-- Rendered twice (phone sheet, desktop panel), so ids carry a prefix. -->
<script lang="ts">
	import { Button } from '#lib/components/ui/button/index.js';

	interface Option {
		value: string;
		label: string;
	}

	let {
		prefix,
		filters,
		categories,
		kinds
	}: {
		prefix: string;
		filters: Record<string, string | number | undefined>;
		categories: Option[];
		kinds: readonly Option[];
	} = $props();

	const control =
		'min-h-11 w-full rounded-xl border border-input bg-card px-3 text-base outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/30';
	const selects = $derived([
		{ name: 'category', label: 'Kategori', all: 'Semua kategori', options: categories },
		{ name: 'kind', label: 'Jenis', all: 'Barang dan jasa', options: kinds }
	]);
</script>

<form method="GET" action="/katalog" class="flex flex-col gap-4">
	<div class="flex flex-col gap-1.5">
		<label for="{prefix}-q" class="text-sm font-semibold">Kata kunci</label>
		<input
			id="{prefix}-q"
			name="q"
			type="search"
			maxlength="100"
			value={filters.q ?? ''}
			class={control}
		/>
	</div>
	{#each selects as select (select.name)}
		<div class="flex flex-col gap-1.5">
			<label for="{prefix}-{select.name}" class="text-sm font-semibold">{select.label}</label>
			<select id="{prefix}-{select.name}" name={select.name} class={control}>
				<option value="">{select.all}</option>
				{#each select.options as option (option.value)}
					<option value={option.value} selected={filters[select.name] === option.value}>
						{option.label}
					</option>
				{/each}
			</select>
		</div>
	{/each}
	<div class="flex flex-col gap-1.5">
		<label for="{prefix}-city" class="text-sm font-semibold">Kota</label>
		<input
			id="{prefix}-city"
			name="city"
			maxlength="100"
			placeholder="Contoh: Bandung"
			value={filters.city ?? ''}
			class={control}
		/>
	</div>
	<fieldset>
		<legend class="mb-1.5 text-sm font-semibold">Harga (Rp)</legend>
		<div class="grid grid-cols-2 gap-2">
			{#each [['min_price', 'Min'], ['max_price', 'Maks']] as [name, label] (name)}
				<input
					{name}
					type="number"
					inputmode="numeric"
					min="0"
					max="1000000000"
					placeholder={label}
					aria-label="Harga {label.toLowerCase()}"
					value={filters[name] ?? ''}
					class={control}
				/>
			{/each}
		</div>
	</fieldset>
	{#if filters.sort}<input type="hidden" name="sort" value={filters.sort} />{/if}
	<Button type="submit" class="min-h-11 rounded-full">Terapkan filter</Button>
</form>
