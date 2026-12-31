<script lang="ts">
	import type { PageProps } from './$types';
	import { ScrollText } from '@lucide/svelte';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import FilterBar from '#lib/components/admin/FilterBar.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Log audit" description="Jejak tindakan penting. Hanya bisa dibaca." noindex />
<FilterBar
	inputs={[
		{ name: 'actor_id', label: 'ID pelaku', type: 'number' },
		{ name: 'action', label: 'Aksi (persis)', type: 'text' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>

{#if data.logs.length}
	<ul class="divide-y overflow-hidden rounded-2xl border bg-card">
		{#each data.logs as log (log.id)}
			<li class="p-4">
				<p class="font-mono text-sm font-semibold break-all">{log.action}</p>
				<p class="text-sm break-words text-muted-foreground">
					{log.target} · {log.actor_id ? `pelaku #${log.actor_id}` : 'sistem'} ·
					{formatWib(log.created_at)}
				</p>
				{#if log.detail || log.ip}
					<details class="text-sm">
						<summary class="min-h-11 cursor-pointer content-center text-primary">Rincian</summary>
						{#if log.ip}<p>IP: {log.ip}</p>{/if}
						{#if log.detail}
							<pre
								class="rounded-lg bg-muted p-3 text-xs break-all whitespace-pre-wrap">{JSON.stringify(
									log.detail,
									null,
									2
								)}</pre>
						{/if}
					</details>
				{/if}
			</li>
		{/each}
	</ul>
{:else}
	<Empty title="Tidak ada catatan" description="Coba longgarkan filternya." icon={ScrollText} />
{/if}
<Pagination meta={data.meta} />
