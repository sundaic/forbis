<script lang="ts">
	import type { Snippet } from 'svelte';
	import MascotStage from '#lib/mascot/MascotStage.svelte';
	import type { Pose } from '#lib/mascot/poses.js';

	let {
		title,
		description,
		actions,
		mascot,
		noindex = false
	}: {
		title: string;
		description?: string;
		actions?: Snippet;
		/** Turns the header into a green banner hosted by a cast member. */
		mascot?: Pose;
		noindex?: boolean;
	} = $props();
</script>

<svelte:head>
	<title>{title} — Forbis</title>
	{#if noindex}<meta name="robots" content="noindex" />{/if}
</svelte:head>

<div
	class={[
		'mb-3 flex flex-wrap justify-between gap-2 sm:mb-6 sm:gap-3',
		mascot ? 'items-end' : 'items-center',
		mascot &&
			'panel-brand pattern-stars relative min-h-24 overflow-hidden rounded-2xl p-4 pr-24 sm:min-h-40 sm:rounded-3xl sm:p-7 sm:pr-44'
	]}
>
	<div class="rise">
		<h1
			class={[
				'text-[clamp(1.5rem,1.3rem+1vw,2rem)] font-extrabold tracking-tight',
				!mascot && 'title-accent'
			]}
		>
			{title}
		</h1>
		{#if description}<p
				class={[
					'hidden max-w-xl sm:mt-1 sm:block',
					mascot ? 'text-primary-foreground/85' : 'text-muted-foreground'
				]}
			>
				{description}
			</p>{/if}
	</div>
	{#if actions}<div class="flex flex-wrap items-center gap-2">{@render actions()}</div>{/if}
	{#if mascot}
		<div class="pop-in absolute right-0 -bottom-3 sm:right-4 sm:bottom-1">
			{#key mascot}
				<MascotStage pose={mascot} wide class="size-28 sm:size-44" />
			{/key}
		</div>
	{/if}
</div>
