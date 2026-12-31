<!-- Two-step confirmation for irreversible actions; works without JavaScript. -->
<script lang="ts">
	import type { Snippet } from 'svelte';

	let { label, warning, children }: { label: string; warning: string; children: Snippet } =
		$props();
</script>

<details class="group">
	<summary
		class="inline-flex min-h-11 cursor-pointer list-none items-center rounded-lg border border-destructive/40 px-3 text-sm font-semibold text-destructive hover:bg-destructive/10"
	>
		{label}
	</summary>
	<div class="mt-2 flex flex-col gap-3 rounded-xl border border-destructive/30 bg-card p-3">
		<p class="text-sm">{warning}</p>
		{@render children()}
	</div>
</details>
