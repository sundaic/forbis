<script lang="ts">
	import type { PageProps } from './$types';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import Filters from '#lib/components/admin-money/Filters.svelte';
	import { formatWib } from '#lib/format.js';

	let { data }: PageProps = $props();
</script>

<PageHeader title="Log audit" description="Jejak tindakan penting. Hanya bisa dibaca." noindex />
<Filters
	fields={[
		{ name: 'actor_id', label: 'ID pelaku', type: 'number' },
		{ name: 'action', label: 'Aksi (persis)', type: 'text' },
		{ name: 'from', label: 'Dari tanggal', type: 'date' },
		{ name: 'to', label: 'Sampai tanggal', type: 'date' }
	]}
/>

{#if data.logs.length}
	<ul class="divide-y overflow-hidden rounded-2xl border bg-card shadow-sm">
		{#each data.logs as log (log.id)}
			<li class="border-l-4 border-l-primary/40 px-3 py-2 sm:px-4">
				<p class="font-mono text-sm font-semibold break-all">{log.action}</p>
				<p class="text-sm break-words text-muted-foreground">
					{log.target} · {log.actor_id ? `pelaku #${log.actor_id}` : 'sistem'} ·
					{formatWib(log.created_at)}
				</p>
				{#if log.detail || log.ip}
					<details class="text-sm">
						<summary class="cursor-pointer py-2.5 text-primary">Rincian</summary>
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
	<Empty title="Tidak ada catatan" description="Coba longgarkan filternya." mascot="santri-think" />
{/if}
<Pagination meta={data.meta} />
