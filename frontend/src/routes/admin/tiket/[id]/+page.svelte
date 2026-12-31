<script lang="ts">
	import type { AdminForm } from '#lib/components/admin/types.js';
	import type { PageProps } from './$types';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { ArrowLeft, Paperclip, Send } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import ActionForm from '#lib/components/admin/ActionForm.svelte';
	import TicketBadge from '#lib/components/admin/TicketBadge.svelte';
	import { TICKET_KIND_LABELS } from '#lib/components/admin/labels.js';
	import { Button } from '#lib/components/ui/button/index.js';
	import { formatWib } from '#lib/format.js';
	import { busy } from '#lib/forms.js';

	let { data, form }: PageProps = $props();

	const ticket = $derived(data.ticket);
	const closed = $derived(ticket.status === 'selesai');
	const reply = $derived(form?.id === 'reply' && !form.success ? form : null);
	const replyErrors = $derived(reply && 'errors' in reply ? reply.errors : undefined);
	const replyValues = $derived(reply && 'values' in reply ? reply.values : undefined);
</script>

<PageHeader title={ticket.subject} noindex>
	{#snippet actions()}
		<Button variant="ghost" class="min-h-11" href={resolve('/admin/tiket')}>
			<ArrowLeft aria-hidden="true" /> Daftar tiket
		</Button>
	{/snippet}
</PageHeader>

<div class="mb-4 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
	<TicketBadge status={ticket.status} overdue={ticket.overdue} />
	<span>
		#{ticket.id} · {TICKET_KIND_LABELS[ticket.kind]} · {ticket.user_name} · Tenggat selesai
		{formatWib(ticket.resolution_due_at)}
	</span>
</div>
<!-- A closed ticket has no form left to show its own refusal. -->
<div class="mb-4">
	<FormMessage
		message={form?.success ?? (closed ? form?.message : undefined)}
		success={Boolean(form?.success)}
	/>
</div>

<div class="flex max-w-3xl flex-col gap-4">
	<ul class="flex flex-col gap-3" aria-label="Percakapan">
		{#each ticket.messages as message (message.id)}
			<li
				class={[
					'max-w-[90%] rounded-2xl border p-4',
					message.author_role === 'admin'
						? 'self-end rounded-br-sm bg-primary/10'
						: 'self-start rounded-bl-sm bg-card shadow-sm'
				]}
			>
				<p class="text-xs font-semibold text-muted-foreground">
					{message.author_role === 'admin' ? 'Admin' : ticket.user_name} ·
					{formatWib(message.created_at)}
				</p>
				<p class="mt-1 break-words whitespace-pre-line">{message.body}</p>
				{#if message.file_id}
					<a
						class="mt-2 inline-flex min-h-11 items-center gap-1 font-semibold text-primary underline"
						href={resolve('/berkas/[id]', { id: String(message.file_id) })}
						data-sveltekit-reload
					>
						<Paperclip class="size-4" aria-hidden="true" /> Lampiran
					</a>
				{/if}
			</li>
		{/each}
	</ul>

	{#if closed}
		<p class="rounded-2xl border bg-card p-4 text-muted-foreground">Tiket ini sudah selesai.</p>
	{:else}
		<form
			method="post"
			action="?/reply"
			enctype="multipart/form-data"
			{@attach enhance((input) => {
				const after = busy(input);
				return async (result) => {
					if (typeof after === 'function') await after(result);
					else await (await after)?.(result);
					if (result.result.type === 'success') input.formElement.reset();
				};
			})}
			class="flex flex-col gap-3 rounded-2xl border border-t-4 border-t-primary bg-card p-3 shadow-sm sm:p-5"
		>
			<input type="hidden" name="form_id" value="reply" />
			<FormMessage message={reply && 'message' in reply ? reply.message : undefined} />
			<Field
				name="body"
				label="Balasan"
				multiline
				required
				maxlength={4000}
				value={replyValues?.body ?? ''}
				error={replyErrors?.body}
			/>
			<Field
				name="attachment"
				label="Lampiran"
				type="file"
				accept="image/jpeg,image/png,image/webp,application/pdf"
				error={replyErrors?.file ?? replyErrors?.file_id}
			/>
			<Button type="submit" class="min-h-11 self-start px-4">
				<Send aria-hidden="true" /> Kirim balasan
			</Button>
		</form>
		<ActionForm id="status" action="?/status" title="Ubah status" submit="Simpan status" {form}>
			{#snippet children(state: AdminForm)}
				<Field
					name="status"
					label="Status"
					required
					value={state.values?.status ?? (ticket.status === 'baru' ? 'diproses' : ticket.status)}
					options={[
						{ value: 'diproses', label: 'Diproses' },
						{ value: 'menunggu_pengguna', label: 'Menunggu pengguna' },
						{ value: 'selesai', label: 'Selesai (tidak bisa dibuka lagi)' }
					]}
					error={state.errors?.status}
				/>
				<Field
					name="note"
					label="Catatan internal"
					multiline
					rows={2}
					maxlength={500}
					value={state.values?.note ?? ''}
					error={state.errors?.note}
				/>
			{/snippet}
		</ActionForm>
	{/if}
</div>
