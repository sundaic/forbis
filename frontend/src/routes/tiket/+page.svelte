<script lang="ts">
	import { ChevronRight, MessagesSquare, Plus } from '@lucide/svelte';
	import AccountShell from '#lib/components/account/AccountShell.svelte';
	import { TICKET_FILTERS, TICKET_KINDS } from '#lib/components/account/tickets.js';
	import { TONE_STRIP, TONE_TILE } from '#lib/components/buyer/status.js';
	import Empty from '#lib/components/Empty.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Pagination from '#lib/components/Pagination.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import { statusLabel } from '#lib/labels.js';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<AccountShell>
	<PageHeader
		title="Tiket bantuan"
		description="Pertanyaan dan pengaduanmu ke tim Forbis."
		mascot="santriwati-point"
		noindex
	>
		{#snippet actions()}
			<Button href="/tiket/baru" variant="secondary" class="mt-1 min-h-11 sm:mt-0">
				<Plus aria-hidden="true" /> Buat tiket
			</Button>
		{/snippet}
	</PageHeader>

	<nav aria-label="Saring status" class="mb-4">
		<ul class="flex flex-wrap gap-2">
			{#each TICKET_FILTERS as filter (filter.label)}
				<li>
					<a
						href={filter.value ? `/tiket?status=${filter.value}` : '/tiket'}
						aria-current={data.status === filter.value ? 'page' : undefined}
						class={[
							'flex min-h-11 items-center rounded-full border px-4 text-sm font-medium',
							data.status === filter.value
								? 'border-primary bg-primary text-primary-foreground'
								: 'bg-card hover:border-primary'
						]}
					>
						{filter.label}
					</a>
				</li>
			{/each}
		</ul>
	</nav>

	{#if data.tickets.length}
		<ul class="flex flex-col gap-3">
			{#each data.tickets as ticket (ticket.id)}
				{const tone = $derived(statusLabel('ticket', ticket.status).tone)}
				<li class="reveal">
					<a
						href={`/tiket/${ticket.id}`}
						class="lift relative flex items-center gap-3 overflow-hidden rounded-2xl border bg-card p-3 pl-4 shadow-sm hover:border-primary sm:p-4 sm:pl-5"
					>
						<span class={['absolute inset-y-0 left-0 w-1.5', TONE_STRIP[tone]]} aria-hidden="true"
						></span>
						<span
							class={['shrink-0 rounded-xl p-2.5 max-sm:hidden', TONE_TILE[tone]]}
							aria-hidden="true"
						>
							<MessagesSquare class="size-5" />
						</span>
						<div class="min-w-0 flex-1">
							<div class="mb-1 flex flex-wrap items-center gap-2">
								<StatusBadge kind="ticket" value={ticket.status} />
								<span class="text-xs text-muted-foreground">
									#{ticket.id} · {TICKET_KINDS[ticket.kind]?.label ?? 'Lainnya'}
								</span>
							</div>
							<p class="font-bold break-words">{ticket.subject}</p>
							<p class="text-xs text-muted-foreground sm:text-sm">
								Diperbarui {formatWib(ticket.updated_at)}
							</p>
						</div>
						<ChevronRight class="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
					</a>
				</li>
			{/each}
		</ul>
	{:else if data.status || data.meta.total}
		<Empty title="Tidak ada tiket di sini" mascot="santri-think" description="Coba saringan lain.">
			<Button href="/tiket" variant="outline">Lihat semua tiket</Button>
		</Empty>
	{:else}
		<Empty
			title="Belum ada tiket"
			mascot="santriwati-wave"
			description="Ada kendala? Ceritakan ke kami, kami bantu."
		>
			<Button href="/tiket/baru">Buat tiket pertama</Button>
		</Empty>
	{/if}
	<Pagination meta={data.meta} />
</AccountShell>
