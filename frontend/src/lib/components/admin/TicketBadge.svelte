<!-- The shared label says "your reply", which is wrong on the admin side. -->
<script lang="ts">
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Badge } from '#lib/components/ui/badge/index.js';

	let { status, overdue = false }: { status: string; overdue?: boolean } = $props();
</script>

{#if status === 'menunggu_pengguna'}
	<Badge variant="secondary">Menunggu pengguna</Badge>
{:else}
	<StatusBadge kind="ticket" value={status} />
{/if}
{#if overdue}<Badge variant="destructive">Lewat tenggat</Badge>{/if}
