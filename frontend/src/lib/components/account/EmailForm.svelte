<script lang="ts">
	import { enhance } from '$app/forms';
	import { ChevronDown, Mail } from '@lucide/svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { StepState } from '#lib/server/account.js';
	import CodeInput from './CodeInput.svelte';
	import ResendButton from './ResendButton.svelte';

	let { email, form }: { email: string; form: StepState | null } = $props();

	const mine = $derived(form?.which === 'email' ? form : null);
	const newEmail = $derived(mine?.values?.new_email ?? '');
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<details class="group rounded-2xl border bg-card" open={Boolean(mine)}>
	<summary class="flex min-h-14 cursor-pointer list-none items-center gap-3 px-4 font-bold sm:px-6">
		<Mail class="size-5 text-primary" aria-hidden="true" />
		Ganti email
		<ChevronDown class="ml-auto size-5 group-open:rotate-180" aria-hidden="true" />
	</summary>
	<div class="flex max-w-md flex-col gap-4 px-4 pb-4 sm:px-6 sm:pb-6">
		<FormMessage message={mine?.success ?? mine?.message} success={Boolean(mine?.success)} />
		{#if mine?.step === 'code'}
			<p class="text-sm">
				Kami kirim satu kode ke <strong class="break-all">{email}</strong> dan satu lagi ke
				<strong class="break-all">{newEmail}</strong>. Setelah diganti, semua perangkat keluar.
			</p>
			<form
				method="POST"
				action="?/emailConfirm"
				{@attach enhance(busy)}
				class="flex flex-col gap-4"
			>
				<input type="hidden" name="new_email" value={newEmail} />
				<CodeInput name="old_code" label="Kode dari email lama" error={mine.errors?.old_code} />
				<CodeInput name="new_code" label="Kode dari email baru" error={mine.errors?.new_code} />
				<Button type="submit" size="lg" class="min-h-11">Ganti email</Button>
			</form>
			<form
				method="POST"
				action="?/emailRequest"
				{@attach enhance(busy)}
				class="flex flex-col items-start"
			>
				<input type="hidden" name="step" value="code" />
				<input type="hidden" name="new_email" value={newEmail} />
				<ResendButton seconds={mine.retryAfter} sent={mine} />
			</form>
			<a href="/akun" data-sveltekit-reload class="text-sm text-muted-foreground underline">
				Batal
			</a>
		{:else}
			<p class="text-sm text-muted-foreground">
				Email sekarang: <span class="break-all">{email}</span>. Kamu perlu kode dari email lama dan
				baru.
			</p>
			<form
				method="POST"
				action="?/emailRequest"
				{@attach enhance(busy)}
				class="flex flex-col gap-4"
			>
				<Field
					name="new_email"
					label="Email baru"
					type="email"
					required
					maxlength={254}
					value={newEmail}
					error={mine?.errors?.new_email}
				/>
				<Button type="submit" variant="outline" size="lg" class="min-h-11">Kirim kode</Button>
			</form>
		{/if}
	</div>
</details>
