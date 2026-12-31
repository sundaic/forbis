<script lang="ts">
	import { enhance } from '$app/forms';
	import { ArrowLeft, Paperclip, Send } from '@lucide/svelte';
	import AccountShell from '#lib/components/account/AccountShell.svelte';
	import AttachmentField from '#lib/components/account/AttachmentField.svelte';
	import { TICKET_KINDS } from '#lib/components/account/tickets.js';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import Mascot from '#lib/mascot/Mascot.svelte';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const ticket = $derived(data.ticket);
	const description = $derived(
		`#${ticket.id} · ${TICKET_KINDS[ticket.kind]?.label ?? 'Lainnya'} · target selesai ${formatWib(ticket.resolution_due_at)}`
	);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<AccountShell>
	<Button href="/tiket" variant="ghost" class="mb-2 min-h-11">
		<ArrowLeft aria-hidden="true" /> Semua tiket
	</Button>
	<PageHeader title={ticket.subject} {description} noindex>
		{#snippet actions()}<StatusBadge kind="ticket" value={ticket.status} />{/snippet}
	</PageHeader>

	<ol class="flex flex-col gap-3" aria-label="Percakapan">
		{#each ticket.messages as message (message.id)}
			{const mine = $derived(message.author_role === 'pengguna')}
			<li
				class={[
					'flex max-w-[90%] items-end gap-2 sm:max-w-[75%]',
					mine ? 'self-end' : 'self-start'
				]}
			>
				{#if !mine}
					<span class="shrink-0 rounded-full bg-primary/10 max-sm:hidden">
						<Mascot pose="santriwati-wave" class="size-10" />
					</span>
				{/if}
				<div
					class={[
						'min-w-0 rounded-2xl border p-3 shadow-sm sm:p-4',
						mine ? 'rounded-br-sm border-primary/30 bg-primary/10' : 'rounded-bl-sm bg-card'
					]}
				>
					<p class="mb-1 text-xs font-bold text-muted-foreground">
						{mine ? 'Kamu' : 'Tim Forbis'} · {formatWib(message.created_at)}
					</p>
					<p class="break-words whitespace-pre-wrap">{message.body}</p>
					{#if message.file_id}
						<a
							href={`/berkas/${message.file_id}`}
							target="_blank"
							class="mt-2 inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-primary underline"
						>
							<Paperclip class="size-4" aria-hidden="true" /> Lihat lampiran
						</a>
					{/if}
				</div>
			</li>
		{/each}
	</ol>

	<div class="mt-4">
		<FormMessage
			message={form?.sent ? 'Balasan terkirim.' : form?.message}
			success={Boolean(form?.sent)}
		/>
	</div>
	{#if ticket.status === 'selesai'}
		<div class="mt-3 flex flex-col items-start gap-3 rounded-2xl border bg-muted p-4">
			<p class="text-sm">Tiket ini sudah selesai. Kalau masih ada kendala, buat tiket baru.</p>
			<Button href="/tiket/baru" class="min-h-11">Buat tiket baru</Button>
		</div>
	{:else}
		<!-- Keyed on the thread length so a sent reply leaves an empty box. -->
		{#key ticket.messages.length}
			<form
				method="POST"
				enctype="multipart/form-data"
				{@attach enhance(busy)}
				class="mt-3 flex flex-col gap-4 rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6"
			>
				<Field
					name="body"
					label="Balasanmu"
					multiline
					rows={4}
					required
					maxlength={4000}
					value={form?.values?.body}
					error={form?.errors?.body}
				/>
				<AttachmentField error={form?.errors?.file ?? form?.errors?.file_id} />
				<div>
					<Button type="submit" size="lg" class="min-h-11">
						<Send aria-hidden="true" /> Kirim
					</Button>
				</div>
			</form>
		{/key}
	{/if}
</AccountShell>
