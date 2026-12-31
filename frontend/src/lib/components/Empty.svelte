<script lang="ts">
	import { Inbox } from '@lucide/svelte';
	import type { Component, Snippet } from 'svelte';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import type { Pose } from '#lib/mascot/poses.js';

	let {
		title,
		description,
		icon: Icon = Inbox,
		mascot,
		children
	}: {
		title: string;
		description?: string;
		icon?: Component<{ class?: string }>;
		/** Shows a cast member instead of the icon. */
		mascot?: Pose;
		children?: Snippet;
	} = $props();
</script>

<div
	class="flex flex-col items-center gap-2 rounded-3xl border border-dashed bg-linear-to-b from-card to-secondary/60 px-6 py-8 text-center sm:py-10"
>
	{#if mascot}
		<Mascot pose={mascot} class="pop-in size-32 sm:size-40" />
	{:else}
		<div class="rounded-full bg-primary/10 p-4 text-primary" aria-hidden="true">
			<Icon class="size-8" />
		</div>
	{/if}
	<p class="text-base font-bold">{title}</p>
	{#if description}<p class="max-w-sm text-sm text-muted-foreground">{description}</p>{/if}
	{#if children}<div class="mt-3 flex flex-wrap justify-center gap-2">
			{@render children()}
		</div>{/if}
</div>
