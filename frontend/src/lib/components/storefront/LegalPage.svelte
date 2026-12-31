<script lang="ts">
	import PageHeader from '#lib/components/PageHeader.svelte';
	import type { Block } from '#lib/server/storefront.js';
	import Markdown from './Markdown.svelte';

	let { title, version, blocks }: { title: string; version: string; blocks: Block[] } = $props();
</script>

<div class="mx-auto max-w-3xl">
	<PageHeader {title} description="Versi {version}" mascot="ustadz-point" />
	<article
		class="rounded-2xl border border-t-4 border-t-primary bg-card p-4 shadow-sm sm:rounded-3xl sm:p-10"
	>
		<Markdown {blocks} />
	</article>
</div>
