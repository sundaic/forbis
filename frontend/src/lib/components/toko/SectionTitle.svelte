<!-- A card heading with its icon in a tinted circle. -->
<script lang="ts">
	import type { Component } from 'svelte';

	let {
		icon: Icon,
		title,
		id
	}: { icon: Component<{ class?: string }>; title: string; id?: string } = $props();
</script>

<div class="flex items-center gap-2">
	<span
		class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary"
		aria-hidden="true"
	>
		<Icon class="size-4" />
	</span>
	<h2 {id} class="text-lg font-bold">{title}</h2>
</div>
