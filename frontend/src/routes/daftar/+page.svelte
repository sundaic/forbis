<script lang="ts">
	import { enhance } from '$app/forms';
	import AuthShell from '#lib/components/account/AuthShell.svelte';
	import CodeStep from '#lib/components/account/CodeStep.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const query = $derived(`&next=${encodeURIComponent(data.next)}`);
	const page = $derived(`/daftar?next=${encodeURIComponent(data.next)}`);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<AuthShell>
	{#if form?.step === 'code'}
		<PageHeader title="Masukkan kode" noindex />
		<CodeStep {form} next={data.next} versions={data.versions} back={page} />
	{:else}
		<PageHeader title="Daftar akun" description="Gratis, selesai dalam satu menit." />
		<div class="flex flex-col gap-4">
			<FormMessage message={form?.message} />
			<form
				method="POST"
				action={`?/request${query}`}
				{@attach enhance(busy)}
				class="flex flex-col gap-4"
			>
				<Field
					name="name"
					label="Nama lengkap"
					autocomplete="name"
					required
					maxlength={100}
					value={form?.values?.name}
					error={form?.errors?.name}
				/>
				<Field
					name="email"
					label="Email"
					type="email"
					autocomplete="email"
					required
					maxlength={254}
					value={form?.values?.email ?? data.email}
					error={form?.errors?.email}
				/>
				<Field
					name="phone"
					label="Nomor HP"
					type="tel"
					autocomplete="tel"
					maxlength={20}
					hint="Contoh: 081234567890"
					value={form?.values?.phone}
					error={form?.errors?.phone}
				/>
				<div>
					<label class="flex min-h-11 items-start gap-3 text-sm">
						<input
							type="checkbox"
							name="setuju"
							required
							checked={Boolean(form?.values?.setuju)}
							aria-describedby={form?.errors?.setuju ? 'setuju-error' : undefined}
							class="mt-0.5 size-5 shrink-0 accent-primary"
						/>
						<span>
							Saya menyetujui
							<a href="/syarat" target="_blank" class="font-semibold underline">Syarat</a>
							(versi {data.versions.terms}) dan
							<a href="/privasi" target="_blank" class="font-semibold underline">
								Kebijakan Privasi
							</a>
							(versi {data.versions.privacy}).
						</span>
					</label>
					{#if form?.errors?.setuju}
						<p id="setuju-error" class="text-sm font-medium text-destructive">
							{form.errors.setuju}
						</p>
					{/if}
				</div>
				<Button type="submit" size="lg" class="min-h-11 w-full">Daftar dan kirim kode</Button>
			</form>
			<p class="border-t pt-4 text-center text-sm">
				Sudah punya akun?
				<a
					href={`/masuk?next=${encodeURIComponent(data.next)}`}
					class="font-semibold text-primary underline"
				>
					Masuk
				</a>
			</p>
		</div>
	{/if}
</AuthShell>
