<script lang="ts">
	let { rows }: { rows: [label: string, value: string | number | null | undefined][] } = $props();
</script>

<dl class="grid grid-cols-1 gap-x-6 gap-y-2 sm:grid-cols-2">
	{#each rows as [label, value] (label)}
		<div class="min-w-0">
			<dt class="text-sm text-muted-foreground">{label}</dt>
			<dd class="font-semibold break-words tabular-nums">{value ?? '-'}</dd>
		</div>
	{/each}
</dl>
