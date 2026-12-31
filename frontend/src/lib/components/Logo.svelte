<script lang="ts">
	/** Hides the word on phones, where the header has no room for it. */
	let { compact = false }: { compact?: boolean } = $props();
</script>

<span class="flex items-center gap-2 text-lg font-bold text-primary">
	<!-- Eight-pointed star: two squares, one turned 45 degrees. -->
	<svg viewBox="0 0 24 24" class="size-6 fill-current" aria-hidden="true">
		<path d="M5 5h14v14H5z" />
		<path d="M12 2.1 21.9 12 12 21.9 2.1 12z" />
		<circle cx="12" cy="12" r="3.5" class="fill-gold" />
	</svg>
	<span class={compact ? 'max-sm:sr-only' : undefined}>Forbis</span>
</span>
