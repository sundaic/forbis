<!-- Secondary detail and forms, folded away; works without JavaScript. -->
<script lang="ts">
	import type { Snippet } from 'svelte';
	import { ChevronDown } from '@lucide/svelte';

	let { title, open, children }: { title: string; open?: boolean; children: Snippet } = $props();
</script>

<details class="group rounded-2xl border bg-card px-3 shadow-sm sm:px-4" {open}>
	<summary
		class="flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 py-2 text-sm font-semibold text-primary [&::-webkit-details-marker]:hidden"
	>
		{title}
		<ChevronDown class="size-4 shrink-0 group-open:rotate-180" aria-hidden="true" />
	</summary>
	<div class="flex flex-col gap-3 border-t pt-3 pb-4">{@render children()}</div>
</details>
