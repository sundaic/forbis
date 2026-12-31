<!-- Forbis' signature on the agreement, confirmed with a code sent to the superadmin. -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import ActionForm from './ActionForm.svelte';
	import type { AdminForm } from './types.js';

	let { versionId, name, form }: { versionId: number; name: string; form: AdminForm | null } =
		$props();

	const otp = $derived(form?.id === 'otp' ? form : null);
</script>

<div class="flex flex-col gap-2 rounded-2xl border bg-card p-4 shadow-sm">
	<p class="text-sm text-muted-foreground">
		Mitra sudah menandatangani. Minta kode OTP, lalu tanda tangani di bawah ini.
	</p>
	<form method="post" action="?/otp" {@attach enhance(busy)}>
		<input type="hidden" name="form_id" value="otp" />
		<Button type="submit" variant="outline" class="min-h-11 px-4">Kirim kode OTP</Button>
	</form>
	<FormMessage message={otp?.success ?? otp?.message} success={Boolean(otp?.success)} />
</div>
<ActionForm
	id="countersign"
	action="?/countersign"
	title="Tanda tangani atas nama Forbis"
	submit="Tanda tangani perjanjian"
	open={Boolean(otp?.success)}
	{form}
>
	{#snippet children(state: AdminForm)}
		<input type="hidden" name="version_id" value={versionId} />
		<Field
			id="countersign-name"
			name="signed_name"
			label="Nama penanda tangan"
			required
			minlength={2}
			maxlength={100}
			value={state.values?.signed_name ?? name}
			error={state.errors?.signed_name}
		/>
		<Field
			id="countersign-otp"
			name="otp_code"
			label="Kode OTP"
			required
			inputmode="numeric"
			autocomplete="one-time-code"
			maxlength={10}
			error={state.errors?.otp_code}
		/>
	{/snippet}
</ActionForm>
