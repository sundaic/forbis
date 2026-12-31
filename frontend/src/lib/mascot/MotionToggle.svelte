<script lang="ts">
	import { Pause, Play } from '@lucide/svelte';
	import { motion, toggleMotion } from './motion.svelte.js';

	let { class: className = '' }: { class?: string } = $props();
</script>

<button
	type="button"
	onclick={toggleMotion}
	class={[
		'flex size-8 items-center justify-center rounded-full bg-card/85 text-foreground shadow-sm backdrop-blur hover:bg-card',
		className
	]}
	aria-label={motion.paused ? 'Jalankan animasi' : 'Jeda animasi'}
>
	{#if motion.paused}
		<Play class="size-3.5" aria-hidden="true" />
	{:else}
		<Pause class="size-3.5" aria-hidden="true" />
	{/if}
</button>
