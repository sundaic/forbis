<script lang="ts">
	import type { PageProps } from './$types';
	import { Download, FileSignature, KeyRound } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import Empty from '#lib/components/Empty.svelte';
	import Field from '#lib/components/Field.svelte';
	import FormMessage from '#lib/components/FormMessage.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import { Button } from '#lib/components/ui/button/index.js';
	import { busy } from '#lib/forms.js';
	import { formatWib } from '#lib/format.js';

	let { data, form }: PageProps = $props();

	const CHECKLIST = [
		['infaq', 'Saya setuju sebagian nilai penjualan disalurkan sebagai infaq sesuai perjanjian.'],
		['pencairan', 'Saya paham cara dan jadwal pencairan dana.'],
		['terlarang', 'Saya tidak akan menjual barang atau jasa yang dilarang.'],
		['sanksi', 'Saya menerima sanksi bila melanggar, termasuk penangguhan usaha.']
	] as const;

	const signedByMe = $derived(data.agreement?.signatures.some((s) => s.party === 'seller'));
	const canSign = $derived(
		!signedByMe && (data.status === 'menunggu_ttd' || data.status === 'aktif')
	);
	const message = $derived(form && 'message' in form ? form.message : null);
	const errors = $derived<Record<string, string>>((form && 'errors' in form && form.errors) || {});
</script>

<!-- eslint-disable svelte/no-navigation-without-resolve -- in-app paths -->

<PageHeader title="Perjanjian kemitraan" noindex />

{#if !data.agreement}
	<Empty
		title="Perjanjian belum diterbitkan"
		description="Kami akan mengabarimu lewat email begitu siap ditandatangani."
		icon={FileSignature}
	/>
{:else}
	{const agreement = $derived(data.agreement)}
	<div class="flex flex-col gap-4">
		{#if data.signedNow}
			<FormMessage success message="Tanda tanganmu sudah tersimpan." />
		{/if}
		{#if !signedByMe && data.status === 'menunggu_ttd'}
			<p class="rounded-2xl border border-gold/50 bg-warning/40 p-4 text-sm">
				<strong>Pendaftaranmu disetujui.</strong> Tinggal satu langkah: baca perjanjian, lalu tanda tangani
				di bawah dengan kode OTP.
			</p>
		{/if}
		{#if signedByMe && data.status === 'menunggu_ttd'}
			<p class="rounded-2xl border border-gold/50 bg-warning/40 p-4 text-sm" role="status">
				<strong>Menunggu tanda tangan Forbis.</strong> Tokomu aktif setelah kami menandatangani.
			</p>
		{/if}

		<section class="rounded-2xl border bg-card p-4 sm:p-6" aria-label="Isi perjanjian">
			<div class="mb-3 flex flex-wrap items-center justify-between gap-2">
				<p class="text-sm text-muted-foreground">Versi {agreement.version}</p>
				<Button variant="outline" href="/toko/perjanjian/unduh" data-sveltekit-reload>
					<Download class="size-4" aria-hidden="true" />Unduh PDF
				</Button>
			</div>
			<!-- svelte-ignore a11y_no_noninteractive_tabindex (a scrollable region must be focusable) -->
			<div
				tabindex="0"
				class="max-h-96 overflow-y-auto rounded-xl bg-muted/50 p-4 text-sm leading-relaxed [&_h1]:mb-3 [&_h1]:text-lg [&_h1]:font-bold [&_h2]:mt-4 [&_h2]:mb-2 [&_h2]:font-bold [&_h3]:mt-3 [&_h3]:font-semibold [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:mb-2"
			>
				<!-- eslint-disable-next-line svelte/no-at-html-tags -- admin-written text, escaped by the API -->
				{@html agreement.content_html}
			</div>
			{#if agreement.signatures.length}
				<ul class="mt-3 text-sm text-muted-foreground">
					{#each agreement.signatures as signature (signature.party)}
						<li>
							{signature.party === 'seller' ? 'Penjual' : 'Forbis'}: {signature.signed_name},
							{formatWib(signature.signed_at)}
						</li>
					{/each}
				</ul>
			{/if}
		</section>

		{#if canSign}
			<form
				method="POST"
				action="?/sign"
				{@attach enhance(busy)}
				class="flex flex-col gap-4 rounded-2xl border bg-card p-4 sm:p-6"
			>
				<h2 class="text-lg font-bold">Tanda tangan</h2>
				<fieldset class="flex flex-col gap-2">
					<legend class="mb-2 text-sm font-semibold">Centang semua pernyataan</legend>
					{#each CHECKLIST as [value, label] (value)}
						<label class="flex min-h-11 items-start gap-3 rounded-xl bg-muted p-3 text-sm">
							<input
								type="checkbox"
								name="checklist"
								{value}
								checked={form?.checked?.includes(value)}
								required
								class="mt-0.5 size-5 shrink-0 accent-primary"
							/>
							{label}
						</label>
					{/each}
				</fieldset>
				<input type="hidden" name="version_id" value={agreement.version_id} />
				<Field
					name="signed_name"
					label="Nama lengkap sebagai tanda tangan"
					value={form?.values?.signed_name ?? ''}
					error={errors.signed_name}
					required
					maxlength={100}
				/>
				<FormMessage {message} />
				<FormMessage
					success
					message={form?.sent && !message ? 'Kode sudah dikirim ke emailmu.' : null}
				/>
				<div class="flex flex-wrap items-end gap-3">
					<div class="min-w-40 flex-1">
						<Field
							name="code"
							label="Kode OTP dari email"
							inputmode="numeric"
							autocomplete="one-time-code"
							error={errors.otp_code}
							required
							maxlength={10}
						/>
					</div>
					<Button variant="outline" type="submit" formaction="?/otp" formnovalidate>
						<KeyRound class="size-4" aria-hidden="true" />{form?.sent
							? 'Kirim ulang'
							: 'Kirim kode'}
					</Button>
				</div>
				<Button type="submit" size="lg">Tanda tangani perjanjian</Button>
			</form>
		{/if}
	</div>
{/if}
