<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';

	let { href, label }: { href: string; label: string } = $props();
</script>

<!-- Paths belong to the route contract in docs/frontend.md. -->
<!-- eslint-disable svelte/no-navigation-without-resolve -->
<a
	{href}
	class="mb-3 inline-flex min-h-11 items-center gap-1.5 rounded-lg text-sm font-semibold text-primary hover:underline print:hidden"
>
	<ArrowLeft class="size-4" aria-hidden="true" />
	{label}
</a>
<!-- eslint-enable svelte/no-navigation-without-resolve -->
