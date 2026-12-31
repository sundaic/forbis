<script lang="ts">
	import { Paperclip } from '@lucide/svelte';
	import type { DisputeMessageOut } from '#lib/api/index.js';
	import Empty from '#lib/components/Empty.svelte';
	import { formatWib } from '#lib/format.js';

	let { messages, canReply = false }: { messages: DisputeMessageOut[]; canReply?: boolean } =
		$props();

	const AUTHOR: Record<string, string> = { pembeli: 'Pembeli', penjual: 'Penjual', admin: 'Admin' };
</script>

{#if messages.length === 0}
	<Empty
		title="Belum ada pesan"
		mascot="ustadz-wave"
		description={canReply
			? 'Ceritakan detail atau kirim foto di bawah ini.'
			: 'Tidak ada percakapan untuk komplain ini.'}
	/>
{:else}
	<ol class="space-y-3" aria-label="Percakapan">
		{#each messages as message (message.id)}
			<li
				class={[
					'w-fit max-w-[85%] rounded-2xl border p-3 shadow-sm',
					message.mine
						? 'ml-auto rounded-br-sm border-primary/30 bg-primary/10'
						: 'rounded-bl-sm bg-card'
				]}
			>
				<p class="text-xs font-bold text-primary">
					{message.mine ? 'Kamu' : (AUTHOR[message.author_role] ?? 'Lainnya')}
				</p>
				<p class="text-sm break-words whitespace-pre-line">{message.body}</p>
				{#if message.file_id}
					<!-- Paths belong to the route contract in docs/frontend.md. -->
					<!-- eslint-disable svelte/no-navigation-without-resolve -->
					<a
						href="/berkas/{message.file_id}"
						data-sveltekit-reload
						class="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-primary underline"
					>
						<Paperclip class="size-4" aria-hidden="true" /> Lihat lampiran
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				{/if}
				<p class="text-xs text-muted-foreground">{formatWib(message.created_at)}</p>
			</li>
		{/each}
	</ol>
{/if}
