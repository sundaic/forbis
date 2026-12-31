<!-- A list that reads well on a phone and on a wide screen alike: one linked row per item. -->
<script
	lang="ts"
	generics="Row extends { key: number | string; href: string; title: string; details: readonly string[] }"
>
	import type { Snippet } from 'svelte';
	import { ChevronRight } from '@lucide/svelte';

	let { rows, badge }: { rows: readonly Row[]; badge?: Snippet<[Row]> } = $props();
</script>

<ul class="divide-y overflow-hidden rounded-2xl border bg-card">
	{#each rows as row (row.key)}
		<li>
			<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- the caller builds the path -->
			<a href={row.href} class="flex min-h-16 items-center gap-3 p-4 hover:bg-muted/60">
				<div class="min-w-0 flex-1">
					<p class="flex flex-wrap items-center gap-2 font-semibold break-words">
						{row.title}
						{@render badge?.(row)}
					</p>
					<p class="text-sm break-words text-muted-foreground">
						{row.details.filter(Boolean).join(' · ')}
					</p>
				</div>
				<ChevronRight class="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
			</a>
		</li>
	{/each}
</ul>
