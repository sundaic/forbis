<script lang="ts">
	let { items }: { items: readonly (readonly [string, string | number | null | undefined])[] } =
		$props();
</script>

<dl class="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2">
	{#each items as [label, value] (label)}
		<div class="min-w-0">
			<dt class="text-xs font-semibold text-muted-foreground uppercase">{label}</dt>
			<dd class="break-words whitespace-pre-line">{value || value === 0 ? value : '—'}</dd>
		</div>
	{/each}
</dl>
