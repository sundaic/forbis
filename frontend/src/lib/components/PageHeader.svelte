<script lang="ts">
	import type { Snippet } from 'svelte';

	let {
		title,
		description,
		actions,
		noindex = false
	}: { title: string; description?: string; actions?: Snippet; noindex?: boolean } = $props();
</script>

<svelte:head>
	<title>{title} — Forbis</title>
	{#if noindex}<meta name="robots" content="noindex" />{/if}
</svelte:head>

<div class="mb-3 flex flex-wrap items-end justify-between gap-2 sm:mb-6 sm:gap-3">
	<div>
		<h1 class="text-[clamp(1.5rem,1.3rem+1vw,2rem)] font-bold">{title}</h1>
		{#if description}<p class="hidden text-muted-foreground sm:mt-1 sm:block">
				{description}
			</p>{/if}
	</div>
	{#if actions}<div class="flex flex-wrap gap-2">{@render actions()}</div>{/if}
</div>
