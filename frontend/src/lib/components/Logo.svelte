<script lang="ts">
	/** Hides the word on phones, where the header has no room for it. */
	let { compact = false }: { compact?: boolean } = $props();
</script>

<span class="flex items-center gap-2 text-lg font-extrabold tracking-tight text-primary">
	<img src="/brand.svg" alt="" width="32" height="32" class="size-8" />
	<span class={compact ? 'max-sm:sr-only' : undefined}>Forbis</span>
</span>
