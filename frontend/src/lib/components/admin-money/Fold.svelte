<!-- Secondary detail and forms, folded away; works without JavaScript. -->
<script lang="ts">
	import type { Snippet } from 'svelte';

	let { title, open, children }: { title: string; open?: boolean; children: Snippet } = $props();
</script>

<details class="rounded-xl border bg-card px-4" {open}>
	<summary class="min-h-11 cursor-pointer py-2.5 font-semibold text-primary">{title}</summary>
	<div class="flex flex-col gap-3 pb-4">{@render children()}</div>
</details>
