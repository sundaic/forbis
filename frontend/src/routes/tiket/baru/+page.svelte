<script lang="ts">
	import { enhance } from '$app/forms';
	import { page } from '$app/state';
	import AccountShell from '#lib/components/account/AccountShell.svelte';
	import AttachmentField from '#lib/components/account/AttachmentField.svelte';
	import { TICKET_KINDS } from '#lib/components/account/tickets.js';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { form }: PageProps = $props();

	// `?jenis=` lets other pages (privacy, help) preselect a kind.
	const kind = $derived(form?.values?.kind ?? page.url.searchParams.get('jenis') ?? 'pengaduan');
</script>

<AccountShell>
	<PageHeader
		title="Buat tiket"
		description="Ceritakan kendalamu sejelas mungkin."
		mascot="santriwati-think"
		noindex
	/>
	<form
		method="POST"
		enctype="multipart/form-data"
		{@attach enhance(busy)}
		class="rise flex flex-col gap-4 rounded-2xl border bg-card p-4 shadow-sm sm:rounded-3xl sm:p-6"
	>
		<FormMessage message={form?.message} />
		<fieldset class="flex flex-col gap-2">
			<legend class="mb-2 text-sm font-semibold">Jenis tiket</legend>
			<div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
				{#each Object.entries(TICKET_KINDS) as [value, info] (value)}
					<label
						class="flex cursor-pointer items-start gap-3 rounded-2xl border-2 p-3 has-checked:border-primary has-checked:bg-primary/5"
					>
						<input
							type="radio"
							name="kind"
							{value}
							required
							checked={kind === value}
							class="mt-1 size-4 shrink-0 accent-primary"
						/>
						<span>
							<span class="block text-sm font-bold">{info.label}</span>
							<span class="block text-xs text-muted-foreground">{info.hint}</span>
						</span>
					</label>
				{/each}
			</div>
			{#if form?.errors?.kind}
				<p class="text-sm font-medium text-destructive">{form.errors.kind}</p>
			{/if}
		</fieldset>
		<Field
			name="subject"
			label="Judul"
			required
			minlength={3}
			maxlength={150}
			value={form?.values?.subject}
			error={form?.errors?.subject}
		/>
		<Field
			name="message"
			label="Pesan"
			multiline
			rows={6}
			required
			maxlength={4000}
			value={form?.values?.message}
			error={form?.errors?.message}
		/>
		<AttachmentField error={form?.errors?.file ?? form?.errors?.file_id} />
		<div class="flex flex-wrap gap-2">
			<Button type="submit" size="lg" class="min-h-11">Kirim tiket</Button>
			<Button href="/tiket" variant="ghost" size="lg" class="min-h-11">Batal</Button>
		</div>
	</form>
</AccountShell>
