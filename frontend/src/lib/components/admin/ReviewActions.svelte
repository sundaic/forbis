<!-- Decision on a submitted application. -->
<script lang="ts">
	import Field from '#lib/components/Field.svelte';
	import ActionForm from './ActionForm.svelte';
	import ReasonField from './ReasonField.svelte';
	import type { AdminForm } from './types.js';

	let { form }: { form: AdminForm | null } = $props();

	const STEPS = [
		['identity', 'Identitas'],
		['alumni', 'Data alumni'],
		['business', 'Profil usaha'],
		['bank', 'Rekening']
	] as const;
</script>

<ActionForm id="approve" action="?/approve" title="Setujui pendaftaran" open {form}>
	<label class="flex min-h-11 items-center gap-3 text-sm font-medium">
		<input type="checkbox" name="alumni_verified" class="size-5 accent-primary" />
		Status alumni sudah saya pastikan (tampil sebagai label "alumni terverifikasi")
	</label>
</ActionForm>
<ActionForm
	id="revise"
	action="?/revise"
	title="Minta perbaikan"
	submit="Kirim catatan"
	description="Isi hanya bagian yang perlu diperbaiki, minimal satu."
	{form}
>
	{#snippet children(state: AdminForm)}
		{#each STEPS as [step, label] (step)}
			<Field
				id="revise-{step}"
				name={step}
				{label}
				multiline
				rows={2}
				minlength={3}
				maxlength={500}
				value={state.values?.[step] ?? ''}
				error={state.errors?.[step]}
			/>
		{/each}
		{#if state.errors?.notes}
			<p class="text-sm font-medium text-destructive">{state.errors.notes}</p>
		{/if}
	{/snippet}
</ActionForm>
<ActionForm id="reject" action="?/reject" title="Tolak pendaftaran" danger {form}>
	{#snippet children(state: AdminForm)}
		<ReasonField prefix="reject" {state} hint="Alasan ini dikirim ke pendaftar." />
	{/snippet}
</ActionForm>
