<script lang="ts">
	import { enhance } from '$app/forms';
	import { ShieldCheck } from '@lucide/svelte';
	import AuthShell from '#lib/components/account/AuthShell.svelte';
	import CodeInput from '#lib/components/account/CodeInput.svelte';
	import CodeStep from '#lib/components/account/CodeStep.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const NOTICES: Record<string, string> = {
		'email-diganti': 'Email sudah diganti. Masuk lagi dengan email barumu.',
		'akun-dihapus': 'Akunmu sudah dihapus. Terima kasih sudah bersama Forbis.',
		'keluar-semua': 'Kamu sudah keluar dari semua perangkat.'
	};
	const query = $derived(`&next=${encodeURIComponent(data.next)}`);
	const page = $derived(`/masuk?next=${encodeURIComponent(data.next)}`);
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- fixed routes, some with a query -->
<AuthShell>
	{#if data.totp}
		<PageHeader title="Verifikasi admin" description="Buka aplikasi autentikatormu." noindex />
		<div class="flex flex-col gap-4">
			<FormMessage message={form?.message} />
			<form
				method="POST"
				action={`?/totp${query}`}
				{@attach enhance(busy)}
				class="flex flex-col gap-4"
			>
				<CodeInput label="Kode autentikator" hint="Kode berganti tiap 30 detik." />
				<Button type="submit" size="lg" class="min-h-11 w-full">
					<ShieldCheck aria-hidden="true" /> Verifikasi
				</Button>
			</form>
			<form method="POST" action={`?/cancel${query}`} {@attach enhance(busy)} class="text-center">
				<Button type="submit" variant="link" class="min-h-11">Batal, masuk dari awal</Button>
			</form>
		</div>
	{:else if form?.step === 'code'}
		<PageHeader title="Masukkan kode" noindex />
		<CodeStep {form} next={data.next} versions={data.versions} back={page} />
	{:else}
		<PageHeader
			title="Masuk"
			description="Assalamualaikum! Masukkan email, kami kirim kode masuk."
			noindex
		/>
		<div class="flex flex-col gap-4">
			{#if !form && data.notice && NOTICES[data.notice]}
				<FormMessage message={NOTICES[data.notice]} success />
			{/if}
			<FormMessage message={form?.message} />
			<form
				method="POST"
				action={`?/request${query}`}
				{@attach enhance(busy)}
				class="flex flex-col gap-4"
			>
				<Field
					name="email"
					label="Email"
					type="email"
					autocomplete="email"
					required
					maxlength={254}
					value={form?.values?.email}
					error={form?.errors?.email}
				/>
				<Button type="submit" size="lg" class="min-h-11 w-full">Kirim kode</Button>
			</form>
			<p class="text-center text-xs text-muted-foreground">
				Dengan masuk, kamu menyetujui
				<a href="/syarat" class="underline">Syarat</a> (versi {data.versions.terms}) dan
				<a href="/privasi" class="underline">Kebijakan Privasi</a> (versi {data.versions.privacy}).
			</p>
			<p class="border-t pt-4 text-center text-sm">
				Belum punya akun?
				<a
					href={`/daftar?next=${encodeURIComponent(data.next)}`}
					class="font-semibold text-primary underline"
				>
					Daftar gratis
				</a>
			</p>
		</div>
	{/if}
</AuthShell>
