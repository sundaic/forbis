<script lang="ts">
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
		>
			Sebelumnya
		</Button>
		<span class="tabular-nums">Halaman {meta.page} dari {pages}</span>
		<Button
			variant="outline"
			href={meta.page < pages ? href(meta.page + 1) : undefined}
			disabled={meta.page >= pages}
		>
			Berikutnya
		</Button>
	</nav>
{/if}
