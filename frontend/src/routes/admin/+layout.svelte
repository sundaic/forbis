<script lang="ts">
	import type { LayoutProps } from './$types';
	import DashboardShell from '#lib/components/DashboardShell.svelte';
	import { adminNav } from '#lib/components/admin/nav.js';

	let { data, children }: LayoutProps = $props();
</script>

<svelte:head><meta name="robots" content="noindex" /></svelte:head>

<DashboardShell label="Panel admin" items={adminNav(data.user?.role)}>
	{@render children()}
</DashboardShell>
