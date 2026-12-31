<!-- Our own legal documents, rendered as elements (never {@html}). -->
<script lang="ts">
	import type { Block } from '#lib/server/storefront.js';

	let { blocks }: { blocks: Block[] } = $props();
</script>

{#snippet inline(text: string)}
	{#each text.split('**') as part, index (index)}
		{#if index % 2}<strong>{part}</strong>{:else}{part}{/if}
	{/each}
{/snippet}

<div class="flex flex-col gap-3 leading-relaxed">
	{#each blocks as block, index (index)}
		{#if block.type === 'heading'}
			<svelte:element
				this={`h${block.level}`}
				class="title-accent mt-4 text-lg font-bold first:mt-0"
			>
				{@render inline(block.text)}
			</svelte:element>
		{:else if block.type === 'paragraph'}
			<p class="whitespace-pre-line">{@render inline(block.text)}</p>
		{:else if block.type === 'list'}
			<svelte:element
				this={block.ordered ? 'ol' : 'ul'}
				class={['flex flex-col gap-1.5 pl-5', block.ordered ? 'list-decimal' : 'list-disc']}
			>
				{#each block.items as item, i (i)}<li>{@render inline(item)}</li>{/each}
			</svelte:element>
		{:else}
			<!-- Cards on phones, a table from sm. -->
			<table class="w-full text-left text-sm">
				<thead class="sr-only sm:not-sr-only">
					<tr>
						{#each block.head as cell, i (i)}
							<th scope="col" class="border-b bg-muted px-3 py-2">{cell}</th>
						{/each}
					</tr>
				</thead>
				<tbody>
					{#each block.rows as row, i (i)}
						<tr class="mb-2 block rounded-lg border p-3 sm:table-row sm:border-0 sm:p-0">
							{#each row as cell, j (j)}
								<td class="block align-top sm:table-cell sm:border-b sm:px-3 sm:py-2">
									<span class="font-semibold sm:hidden">{block.head[j]}: </span>
									{@render inline(cell)}
								</td>
							{/each}
						</tr>
					{/each}
				</tbody>
			</table>
		{/if}
	{/each}
</div>
