<!-- Decorative. The photo collage is the no-JS, reduced-motion and no-WebGL version. -->
<script lang="ts">
	import { onMount } from 'svelte';

	const photos = [1, 2, 3, 4].map((n) => `/img/hero-${n}.webp`);

	let canvas: HTMLCanvasElement;
	let ready = $state(false);

	onMount(() => {
		const saveData = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData;
		if (saveData || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

		let cleanup: (() => void) | undefined;
		let gone = false;
		// Three.js is fetched only here, after the page is already usable.
		import('./hero-scene.js')
			.then(({ mountHeroScene }) => mountHeroScene(canvas, photos))
			.then((stop) => {
				if (gone) return stop();
				cleanup = stop;
				ready = true;
			})
			// No WebGL or a blocked chunk: the collage simply stays.
			.catch(() => {});
		return () => {
			gone = true;
			cleanup?.();
		};
	});
</script>

<div class="relative h-full w-full overflow-hidden" aria-hidden="true">
	<div
		class={[
			'absolute inset-0 grid grid-cols-4 content-center gap-2 p-4 transition-opacity duration-500 lg:grid-cols-2 lg:gap-3',
			ready && 'opacity-0'
		]}
	>
		{#each photos as photo, index (photo)}
			<img
				src={photo}
				alt=""
				width="600"
				height="600"
				class={[
					'aspect-square w-full max-w-44 rounded-2xl object-cover shadow-xl',
					index % 2 ? 'translate-y-3' : 'justify-self-end'
				]}
			/>
		{/each}
	</div>
	<canvas
		bind:this={canvas}
		class={[
			'absolute inset-0 size-full transition-opacity duration-700',
			ready ? 'opacity-100' : 'opacity-0'
		]}
	></canvas>
</div>
