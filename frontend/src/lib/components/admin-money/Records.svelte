<!-- A money list as cards: the same layout works from 320px up. -->
<script lang="ts" module>
	import type { StatusKind } from '#lib/labels.js';

	export interface Row {
		title: string;
		href?: string;
		amount?: number;
		status?: [StatusKind, string];
		lines?: (string | false | null | undefined)[];
		file?: [label: string, id: number | null | undefined][];
	}
</script>

<script lang="ts" generics="T extends { id: number }">
	import type { Snippet } from 'svelte';
	import Empty from '#lib/components/Empty.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { formatRupiah } from '#lib/format.js';

	let {
		items,
		row,
		empty,
		actions
	}: {
		items: T[];
		row: (item: T) => Row;
		empty: string;
		actions?: Snippet<[T]>;
	} = $props();
</script>

{#if items.length === 0}
	<Empty title={empty} description="Coba ubah filter, atau cek lagi nanti." />
{:else}
	<ul class="flex flex-col gap-3">
		{#each items as item (item.id)}
			{const view = $derived(row(item))}
			<li class="rounded-2xl border bg-card p-4">
				<div class="flex flex-wrap items-start justify-between gap-x-4 gap-y-1">
					<div class="flex min-w-0 flex-wrap items-center gap-2">
						{#if view.href}
							<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- admin route -->
							<a href={view.href} class="inline-flex min-h-11 items-center font-bold underline">
								{view.title}
							</a>
						{:else}
							<p class="font-bold break-words">{view.title}</p>
						{/if}
						{#if view.status}<StatusBadge kind={view.status[0]} value={view.status[1]} />{/if}
					</div>
					{#if view.amount !== undefined}
						<p class="text-lg font-bold tabular-nums">{formatRupiah(view.amount)}</p>
					{/if}
				</div>
				{#each (view.lines ?? []).filter(Boolean) as line, index (index)}
					<p class="text-sm break-words text-muted-foreground tabular-nums">{line}</p>
				{/each}
				{#each (view.file ?? []).filter(([, id]) => id) as [label, id] (label)}
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- private file route -->
					<a href="/berkas/{id}" class="mr-4 inline-flex min-h-11 items-center text-sm underline">
						{label}
					</a>
				{/each}
				{#if actions}<div class="mt-2 flex flex-col gap-2 empty:hidden">
						{@render actions(item)}
					</div>{/if}
			</li>
		{/each}
	</ul>
{/if}
