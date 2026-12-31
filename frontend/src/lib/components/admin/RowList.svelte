<!-- A list that reads well on a phone and on a wide screen alike: one linked row per item. -->
<script
	lang="ts"
	generics="Row extends { key: number | string; href: string; title: string; details: readonly string[] }"
>
	import type { Component, Snippet } from 'svelte';
	import { ChevronRight } from '@lucide/svelte';

	let {
		rows,
		icon: Icon,
		badge
	}: {
		rows: readonly Row[];
		icon: Component<{ class?: string }>;
		badge?: Snippet<[Row]>;
	} = $props();
</script>

<ul class="grid grid-cols-1 gap-2 xl:grid-cols-2">
	{#each rows as row (row.key)}
		<li class="min-w-0">
			<!-- eslint-disable svelte/no-navigation-without-resolve -- the caller builds the path -->
			<a
				href={row.href}
				class="lift flex h-full min-h-16 items-center gap-3 rounded-2xl border bg-card p-3 shadow-sm hover:border-primary/50"
			>
				<span
					class="hidden shrink-0 rounded-xl bg-primary/10 p-2.5 text-primary min-[24rem]:block"
					aria-hidden="true"
				>
					<Icon class="size-5" />
				</span>
				<div class="min-w-0 flex-1">
					<p class="flex flex-wrap items-center gap-x-2 gap-y-1 font-semibold break-words">
						{row.title}
						{@render badge?.(row)}
					</p>
					<p class="text-sm break-words text-muted-foreground">
						{row.details.filter(Boolean).join(' · ')}
					</p>
				</div>
				<ChevronRight class="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
			</a>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
		</li>
	{/each}
</ul>
