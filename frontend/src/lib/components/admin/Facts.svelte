<script lang="ts">
	let { items }: { items: readonly (readonly [string, string | number | null | undefined])[] } =
		$props();
</script>

<!-- On phones long values take the whole row; dense flow fills the gap they would leave. -->
<dl class="grid grid-flow-row-dense grid-cols-1 gap-2 min-[22rem]:grid-cols-2">
	{#each items as [label, value] (label)}
		<div
			class={[
				'min-w-0 rounded-xl bg-muted/50 px-3 py-2',
				String(value ?? '').length > 22 && 'min-[22rem]:max-sm:col-span-2'
			]}
		>
			<dt class="text-xs font-semibold text-muted-foreground uppercase">{label}</dt>
			<dd class="font-medium break-words whitespace-pre-line tabular-nums">
				{value || value === 0 ? value : '—'}
			</dd>
		</div>
	{/each}
</dl>
