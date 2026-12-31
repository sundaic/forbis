<!-- A live, moving cast member. The still picture is the loading, no-WebGL, and data-saver version. -->
<script lang="ts">
	import { onMount } from 'svelte';
	import type { Action } from './animate.js';
	import type { Who } from './outfits.js';
	import { loadMotion, motion } from './motion.svelte.js';
	import MotionToggle from './MotionToggle.svelte';
	import type { Pose } from './poses.js';

	let {
		who,
		action,
		pose,
		wide = false,
		class: className = 'size-40'
	}: {
		/** Default to the pose's character and movement. */
		who?: Who;
		action?: Action;
		pose: Pose;
		/** Only animate from tablet width up; phones keep the still picture. */
		wide?: boolean;
		class?: string;
	} = $props();

	let canvas: HTMLCanvasElement;
	let stage = $state.raw<{ setPaused: (value: boolean) => void; destroy: () => void }>();

	onMount(() => {
		loadMotion();
		if (wide && window.innerWidth < 640) return;
		if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
		let gone = false;
		Promise.all([import('./stage.js'), import('./scenes.js')])
			.then(([{ mountStage }, { portrait }]) => {
				const [name, move] = pose.split('-') as [Who, Action];
				if (!gone) stage = mountStage(canvas, portrait(who ?? name, action ?? move));
			})
			// No WebGL or a blocked chunk: the picture simply stays.
			.catch(() => {});
		return () => {
			gone = true;
			stage?.destroy();
		};
	});

	$effect(() => stage?.setPaused(motion.paused));
</script>

<div class={['relative shrink-0', className]}>
	<img
		src={`/mascot/${pose}.webp`}
		alt=""
		width="480"
		height="480"
		class={['absolute inset-0 size-full', stage && 'opacity-0']}
	/>
	<canvas
		bind:this={canvas}
		aria-hidden="true"
		class={['absolute inset-0 size-full', !stage && 'opacity-0']}
	></canvas>
	{#if stage}<MotionToggle class="absolute right-0 bottom-0" />{/if}
</div>
