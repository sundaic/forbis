<script lang="ts">
	import { Inbox } from '@lucide/svelte';
	import type { Component, Snippet } from 'svelte';

	let {
		title,
		description,
		icon: Icon = Inbox,
		children
	}: {
		title: string;
		description?: string;
		icon?: Component<{ class?: string }>;
		children?: Snippet;
	} = $props();
</script>

<div
	class="flex flex-col items-center gap-2 rounded-2xl border border-dashed bg-card px-6 py-12 text-center"
>
	<div class="rounded-full bg-primary/10 p-4 text-primary" aria-hidden="true">
		<Icon class="size-8" />
	</div>
	<p class="text-base font-bold">{title}</p>
	{#if description}<p class="max-w-sm text-sm text-muted-foreground">{description}</p>{/if}
	{#if children}<div class="mt-3 flex flex-wrap justify-center gap-2">
			{@render children()}
		</div>{/if}
</div>
