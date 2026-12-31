<script lang="ts">
	import { ChevronLeft, ChevronRight } from '@lucide/svelte';
	import { page } from '$app/state';
	import { Button } from '#lib/components/ui/button/index.js';

	let { meta }: { meta: { page: number; per_page: number; total: number } } = $props();

	const pages = $derived(Math.max(1, Math.ceil(meta.total / meta.per_page)));

	function href(target: number): string {
		const url = new URL(page.url.href);
		url.searchParams.set('page', String(target));
		return url.pathname + url.search;
	}
</script>

{#if pages > 1}
	<nav
		aria-label="Halaman"
		class="mt-6 flex flex-wrap items-center justify-center gap-2 text-sm sm:gap-3"
	>
		<Button
			variant="outline"
			href={meta.page > 1 ? href(meta.page - 1) : undefined}
			disabled={meta.page <= 1}
			class="rounded-full bg-card px-4"
		>
			<ChevronLeft aria-hidden="true" />
			Sebelumnya
		</Button>
		<span class="rounded-full bg-primary/10 px-3 py-1 font-semibold text-primary tabular-nums">
			Halaman {meta.page} dari {pages}
		</span>
		<Button
			variant="outline"
			href={meta.page < pages ? href(meta.page + 1) : undefined}
			disabled={meta.page >= pages}
			class="rounded-full bg-card px-4"
		>
			Berikutnya
			<ChevronRight aria-hidden="true" />
		</Button>
	</nav>
{/if}
