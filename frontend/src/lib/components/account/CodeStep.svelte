<!-- Second step of sign in and sign up: the code, plus resend and "change email". -->
<script lang="ts">
	import { enhance } from '$app/forms';
	import { MailCheck } from '@lucide/svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy, type FormState } from '#lib/forms.js';
	import CodeInput from './CodeInput.svelte';
	import ResendButton from './ResendButton.svelte';

	let {
		form,
		next,
		versions,
		back
	}: {
		form: FormState & { retryAfter?: number; success?: string };
		next: string;
		versions: { terms: string; privacy: string };
		back: string;
	} = $props();

	const values = $derived(form.values ?? {});
	const query = $derived(`&next=${encodeURIComponent(next)}`);
	const unregistered = $derived(Boolean(form.errors?.name));
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<div class="flex flex-col gap-4">
	<p class="flex items-start gap-3 rounded-xl bg-primary/10 p-3 text-sm">
		<MailCheck class="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
		<span>
			Kami kirim kode ke <strong class="break-all">{values.email}</strong>. Berlaku 10 menit; cek
			juga folder spam.
		</span>
	</p>
	<FormMessage message={form.success ?? form.message} success={Boolean(form.success)} />
	{#if unregistered}
		<p class="text-sm">
			<a
				href={`/daftar?email=${encodeURIComponent(values.email)}${query}`}
				class="font-semibold text-primary underline"
			>
				Daftar dulu di sini
			</a>
		</p>
	{/if}

	<form
		method="POST"
		action={`?/verify${query}`}
		{@attach enhance(busy)}
		class="flex flex-col gap-4"
	>
		<input type="hidden" name="email" value={values.email} />
		<input type="hidden" name="name" value={values.name} />
		<input type="hidden" name="phone" value={values.phone} />
		<input type="hidden" name="terms_version" value={versions.terms} />
		<input type="hidden" name="privacy_version" value={versions.privacy} />
		<CodeInput error={form.errors?.code} />
		<Button type="submit" size="lg" class="min-h-11 w-full">Verifikasi dan masuk</Button>
	</form>

	<form
		method="POST"
		action={`?/request${query}`}
		{@attach enhance(busy)}
		class="flex flex-col items-center"
	>
		<input type="hidden" name="step" value="code" />
		<input type="hidden" name="email" value={values.email} />
		<input type="hidden" name="name" value={values.name} />
		<input type="hidden" name="phone" value={values.phone} />
		<ResendButton seconds={form.retryAfter} sent={form} />
	</form>
	<a href={back} data-sveltekit-reload class="text-center text-sm text-muted-foreground underline">
		Ganti email
	</a>
</div>
