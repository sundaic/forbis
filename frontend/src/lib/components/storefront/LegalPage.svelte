<script lang="ts">
	import PageHeader from '#lib/components/PageHeader.svelte';
	import type { Block } from '#lib/server/storefront.js';
	import Markdown from './Markdown.svelte';

	let { title, version, blocks }: { title: string; version: string; blocks: Block[] } = $props();
</script>

<div class="mx-auto max-w-3xl">
	<PageHeader {title} description="Versi {version}" />
	<article class="rounded-2xl border bg-card p-4 sm:p-8">
		<Markdown {blocks} />
	</article>
</div>
