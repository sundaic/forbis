<!--
	The living market on the home page. The row of mascots is the loading, no-WebGL, and data-saver
	version; reduced motion shows the market standing still.
-->
<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { loadMotion, motion } from '#lib/mascot/motion.svelte.js';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import MotionToggle from '#lib/mascot/MotionToggle.svelte';

	let { categories }: { categories: { slug: string; name: string }[] } = $props();

	let canvas: HTMLCanvasElement;
	let said = $state<{ text: string; x: number; y: number }>();
	let quiet: ReturnType<typeof setTimeout>;
	let stage = $state.raw<{ setPaused: (value: boolean) => void; destroy: () => void }>();

	onMount(() => {
		loadMotion();
		if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
		let gone = false;
		// Three.js is fetched only here, after the page is already usable. The font is awaited so
		// the stall boards are painted with it.
		Promise.all([import('#lib/mascot/market.js'), document.fonts.ready])
			.then(([{ mountMarket }]) => {
				if (gone) return;
				stage = mountMarket(canvas, categories, {
					onPick: (slug) => {
						// eslint-disable-next-line svelte/no-navigation-without-resolve -- route contract
						void goto(`/katalog?category=${slug}`);
					},
					onSay: (line) => {
						said = line;
						clearTimeout(quiet);
						quiet = setTimeout(() => (said = undefined), 3200);
					}
				});
			})
			// No WebGL or a blocked chunk: the mascots simply stay.
			.catch(() => {});
		return () => {
			gone = true;
			clearTimeout(quiet);
			stage?.destroy();
		};
	});

	$effect(() => stage?.setPaused(motion.paused));
</script>

<div class="relative h-full w-full overflow-hidden">
	<div
		class={[
			'absolute inset-0 flex items-end justify-center transition-opacity duration-500',
			stage && 'opacity-0'
		]}
		aria-hidden="true"
	>
		<Mascot pose="santriwati-wave" class="aspect-square w-[30%]" />
		<Mascot pose="santri-wave" class="aspect-square w-[36%]" />
		<Mascot pose="kurir-carry" class="aspect-square w-[30%]" />
	</div>
	<canvas
		bind:this={canvas}
		aria-hidden="true"
		class={[
			'absolute inset-0 size-full touch-pan-y transition-opacity duration-700',
			stage ? 'opacity-100' : 'opacity-0'
		]}
	></canvas>
	<div aria-live="polite">
		{#if said}
			{#key said}
				<p
					class="pop-in pointer-events-none absolute z-10 w-max max-w-48 -translate-x-1/2 -translate-y-full rounded-2xl bg-card px-3 py-1.5 text-center text-xs font-semibold text-foreground shadow-lg sm:text-sm"
					style:left="clamp(6.25rem, {said.x * 100}%, 100% - 6.25rem)"
					style:top="clamp(4.5rem, {said.y * 100}%, 100%)"
				>
					{said.text}
				</p>
			{/key}
		{/if}
	</div>
	{#if stage}
		<MotionToggle class="absolute right-2 bottom-2" />
	{/if}
</div>
