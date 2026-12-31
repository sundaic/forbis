<script lang="ts">
	import { BadgeCheck } from '@lucide/svelte';

	let { labels }: { labels: string[] } = $props();
</script>

{#if labels.length}
	<ul class="flex flex-wrap gap-2" aria-label="Label">
		{#each labels as label (label)}
			<li
				class={[
					'flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold',
					label.startsWith('Dalam Proses')
						? 'bg-warning text-warning-foreground'
						: 'bg-primary/10 text-primary'
				]}
			>
				{#if !label.startsWith('Dalam Proses')}
					<BadgeCheck class="size-3.5" aria-hidden="true" />
				{/if}
				{label}
			</li>
		{/each}
	</ul>
{/if}
