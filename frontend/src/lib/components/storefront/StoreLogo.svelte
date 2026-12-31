<script lang="ts">
	import { Store } from '@lucide/svelte';

	let { src, class: className }: { src: string | null; class?: string } = $props();
</script>

<div
	class={[
		'flex shrink-0 items-center justify-center overflow-hidden rounded-2xl border bg-muted text-primary',
		className
	]}
>
	{#if src}
		<img {src} alt="" width="96" height="96" class="size-full object-cover" />
	{:else}
		<Store class="size-1/2" aria-hidden="true" />
	{/if}
</div>
